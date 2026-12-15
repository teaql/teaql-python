from typing import Dict, Any, Optional, List, Awaitable, Callable, TypeVar
import asyncio
import contextvars
from copy import copy, deepcopy
from inspect import iscoroutinefunction, signature
from dataclasses import dataclass
from array import array
from datetime import date, datetime, timedelta, timezone

from .business_clock import BusinessClock, SystemBusinessClock
from .internal_id import InternalIdAllocator, validate_internal_id_allocator
from .extensions import (
    Checker, CheckerRegistry, RequestPolicyInput, RuntimeTelemetryAdapter,
    RuntimeTelemetryInput,
    SafeAuditEventSink, SchemaCapability, validate_checker_registry,
    validate_request_policy, validate_runtime_telemetry,
    validate_safe_audit_sink, validate_schema_capability,
)
from .object_reference import ObjectReferenceCodec, ObjectReferenceError, ObjectReferenceIdentity
from .entity_reference import (
    EntityReferenceClaims,
    EntityReferenceCodec,
    EntityReferenceTokenError,
    decode_raw_entity_reference,
    encode_raw_entity_reference,
    raw_entity_references_enabled,
    validate_decoded_reference,
    validate_reference_request,
)


TEntity = TypeVar("TEntity")
TResult = TypeVar("TResult")
EntityInitializer = Callable[["UserContext", Any], None]

@dataclass(frozen=True)
class ContextEntityRef:
    entity: str
    id: int

@dataclass(frozen=True)
class FixEvidence:
    entity_type: str
    model_path: str
    source: str
    source_label: str

class ContextRootError(Exception):
    def __init__(self, reason: str, expected_type: str, active_root: Optional[ContextEntityRef] = None):
        self.reason = reason
        self.expected_type = expected_type
        self.active_root = active_root
        super().__init__(f"context root {reason}: expected {expected_type}")

import threading
import time


_local_cache = {}
_local_cache_lock = threading.RLock()
_local_locks = {}
_local_lock_condition = threading.Condition(threading.RLock())

@dataclass(frozen=True)
class RetainedIdSet:
    query_key: str
    ids: array
    expires_at: float

class InMemoryIdSetStore:
    def __init__(self, max_entries: int = 64, max_bytes: int = 256 << 20):
        self._lock = threading.RLock()
        self._sets: Dict[str, RetainedIdSet] = {}
        self._max_entries = max_entries
        self._max_bytes = max_bytes

    def get(self, query_key: str) -> Optional[RetainedIdSet]:
        with self._lock:
            retained = self._sets.get(query_key)
            if retained is not None and retained.expires_at <= time.time():
                self._sets.pop(query_key, None)
                return None
            return retained

    def put(self, retained: RetainedIdSet) -> None:
        size = len(retained.ids) * retained.ids.itemsize
        if size > self._max_bytes:
            raise ValueError("retained ID set exceeds store memory ceiling")
        with self._lock:
            while self._sets and (len(self._sets) >= self._max_entries or
                                  sum(len(value.ids) * value.ids.itemsize for value in self._sets.values()) + size > self._max_bytes):
                oldest = min(self._sets, key=lambda key: self._sets[key].expires_at)
                self._sets.pop(oldest, None)
            self._sets[retained.query_key] = retained

    def invalidate(self, query_key: str) -> None:
        with self._lock:
            self._sets.pop(query_key, None)

_default_id_set_store = InMemoryIdSetStore()


class UserContext:
    def __init__(self, *, runtime_logger=None, log_name=None, model_names=(), object_reference_codec=None):
        self._object_reference_codec = object_reference_codec
        from .logging import RuntimeLogger, default_runtime_logger
        def resolve_runtime_logger():
            if runtime_logger is not None:
                return runtime_logger
            if log_name is not None or model_names:
                return RuntimeLogger(log_name, model_names=model_names)
            return default_runtime_logger()

        self._runtime_logger = resolve_runtime_logger()
        self._resources: Dict[str, Any] = {}
        self._resources["sql_log_options"] = SqlLogOptions.all()
        self._resources["diagnostic_sql_log_sink"] = RuntimeDiagnosticSqlLogSink(self._runtime_logger)
        self._metadata: Optional[Any] = None
        self._user_identifier: str = ""
        self._entities: List[Any] = []
        self._initial_graphs: List[Any] = []
        self._root_graphs: List[Any] = []
        self._standard_audit_sink: Optional[Any] = None
        self._app_audit_sink: Optional[Any] = None
        self._entity_initializers: Dict[str, List[EntityInitializer]] = {}
        self._managed_entities: List[Any] = []
        from .telemetry_startup import default_telemetry
        self._runtime_telemetry = default_telemetry()
        self._id_set_store = _default_id_set_store
        self._id_set_plan = "ID_SET_DISABLED"
        self._id_set_count = 0
        self._id_set_count_accuracy = "UNKNOWN"
        self._graph_save_lock = asyncio.Lock()
        # This variable is a fail-fast re-entry guard, not an ambient session
        # or a trace stack. Children receive the session explicitly.
        self._graph_save_guard = contextvars.ContextVar(
            f"teaql_graph_save_guard_{id(self)}", default=None
        )
        self._graph_session = None
        self._business_operation = None
        self._context_transaction = None
        self._audit_journal = None
        self._fix_evidence_current: List[FixEvidence] = []
        self._fix_evidence_last: List[FixEvidence] = []
        self._checked_mutations = set()
        self._business_clock: BusinessClock = SystemBusinessClock()
        self._entity_reference_codec: Optional[EntityReferenceCodec] = None
        self._internal_id_allocator: Optional[InternalIdAllocator] = None
        self._explicit_schema_provider = False
        from .mutation_policy import MutationPolicyRuntimeState
        self._mutation_policy = MutationPolicyRuntimeState()
        from .checker_message_catalog import BUILTIN
        from .checker_message_presentation import EMPTY
        from .checker_messages import standard_checker_message_renderer, default_checker_message_warning
        self._checker_message_catalog = BUILTIN
        self._checker_presentation_model = EMPTY
        self._checker_message_renderer = standard_checker_message_renderer
        self._checker_message_warning = default_checker_message_warning
        from .i18n import I18nCatalog
        I18nCatalog.builtin()  # Warm legacy fallback resources at composition, not at a validation failure.

    def begin_fix_evidence(self):
        self._fix_evidence_current = []
        return self

    def record_fix_evidence(self, entity_type: str, model_path: str, source: str, source_label: str):
        normalized = source_label.lower()
        if not entity_type or not model_path or source not in ("clock", "context") or not source_label \
                or "authorization" in normalized or "cookie" in normalized or "token=" in normalized:
            raise ValueError("Fix evidence must contain only safe framework provenance labels")
        self._fix_evidence_current.append(FixEvidence(entity_type, model_path, source, source_label))
        return self

    def finish_fix_evidence(self):
        self._fix_evidence_last = list(self._fix_evidence_current)
        self._fix_evidence_current = []
        return self

    def last_fix_evidence(self):
        return tuple(self._fix_evidence_last)

    @classmethod
    def new(cls, **logging_configuration) -> 'UserContext':
        return cls(**logging_configuration)

    def with_active_root(self, root: ContextEntityRef) -> 'UserContext':
        if not isinstance(root, ContextEntityRef):
            raise TypeError("active root must be ContextEntityRef")
        self.insert_resource("active_root", root)
        return self

    def require_active_root(self, expected_type: str) -> ContextEntityRef:
        root = self.get_resource("active_root")
        if not isinstance(root, ContextEntityRef):
            raise ContextRootError("missing", expected_type)
        if root.entity != expected_type:
            raise ContextRootError("type_mismatch", expected_type, root)
        return root

    @property
    def object_reference_codec(self) -> Optional[ObjectReferenceCodec]:
        return self._object_reference_codec

    def with_object_reference_codec(self, codec: Optional[ObjectReferenceCodec]):
        """Bind the runtime-selected implementation while assembling this context."""
        self._object_reference_codec = codec
        return self

    def protect_object_reference(self, object_type: str, identity: ObjectReferenceIdentity) -> str:
        if self._object_reference_codec is None:
            raise ObjectReferenceError("REFERENCE_UNAVAILABLE")
        try:
            reference = self._object_reference_codec.protect(self, object_type, identity)
            if not isinstance(reference, str) or not reference:
                raise ObjectReferenceError("REFERENCE_PROTECT_FAILED")
            return reference
        except ObjectReferenceError:
            raise
        except Exception:
            raise ObjectReferenceError("REFERENCE_PROTECT_FAILED") from None

    def restore_object_reference(self, reference: str, expected_type: str) -> ObjectReferenceIdentity:
        if self._object_reference_codec is None:
            raise ObjectReferenceError("REFERENCE_UNAVAILABLE")
        try:
            identity = self._object_reference_codec.restore(self, reference, expected_type)
            if identity is None:
                raise ObjectReferenceError("REFERENCE_RESTORE_FAILED")
            return identity
        except ObjectReferenceError:
            raise
        except Exception:
            raise ObjectReferenceError("REFERENCE_RESTORE_FAILED") from None

    def with_entity_reference_codec(
        self, codec: EntityReferenceCodec
    ) -> 'UserContext':
        if codec is None:
            raise TypeError("entity reference codec is required")
        self._entity_reference_codec = codec
        return self

    def encode_entity_reference(
        self,
        entity_type: str,
        entity_id: int,
        version: int,
        purpose: str,
        lifetime: timedelta,
    ) -> str:
        if self._entity_reference_codec is not None:
            return self._entity_reference_codec.encode_entity_reference(
                entity_type, entity_id, version, purpose, lifetime
            )
        if not raw_entity_references_enabled():
            raise EntityReferenceTokenError("ENTITY_REFERENCE_CODEC_REQUIRED")
        validate_reference_request(entity_type, entity_id, version, purpose, lifetime)
        now = datetime.now(timezone.utc)
        return encode_raw_entity_reference(
            EntityReferenceClaims(
                entity_type, entity_id, version, now, now + lifetime, purpose
            )
        )

    def decode_entity_reference(
        self, token: str, expected_entity_type: str, purpose: str
    ) -> EntityReferenceClaims:
        if self._entity_reference_codec is not None:
            return self._entity_reference_codec.decode_entity_reference(
                token, expected_entity_type, purpose
            )
        if not raw_entity_references_enabled():
            raise EntityReferenceTokenError("ENTITY_REFERENCE_CODEC_REQUIRED")
        claims = decode_raw_entity_reference(token)
        validate_decoded_reference(
            claims, datetime.now(timezone.utc), expected_entity_type, purpose
        )
        return claims

    async def transaction(self, work: Callable[["UserContext"], Awaitable[TResult]]) -> TResult:
        """Run multiple graph saves on a single provider transaction."""
        from .context_transaction import _ContextTransaction, TransactionOutcomeUnknown
        from .graph_session import GraphCommittedError

        if self._context_transaction is not None:
            self._context_transaction.require_writable()
            try:
                return await work(self)
            except BaseException as failure:
                self._record_save_failure(failure)
                raise

        if self._business_operation is not None:
            raise RuntimeError("cannot start a transaction inside a business operation")
        guard = self._graph_save_guard.get()
        if self._graph_session is not None or (guard is not None and guard["active"]):
            raise RuntimeError("cannot start a transaction inside an independent graph save")
        provider = self.require_resource("dataService")
        begin = getattr(provider, "begin", None)
        if not callable(begin):
            raise RuntimeError("configured dataService does not support transactions")

        scope = _ContextTransaction()
        view = copy(self)
        view._resources = dict(self._resources)
        view._graph_save_lock = asyncio.Lock()
        view._graph_save_guard = contextvars.ContextVar("teaql_transaction_graph_save", default=None)
        view._context_transaction = scope
        transaction = await self._call_transaction_method(begin, self)
        view._resources["dataService"] = transaction
        try:
            try:
                result = await work(view)
                if scope.failure is not None:
                    raise scope.failure
            except BaseException as failure:
                scope.active = False
                try:
                    await self._finish_graph_transaction(transaction, "rollback", self)
                except BaseException:
                    scope.fence_graphs()
                    raise TransactionOutcomeUnknown() from None
                await scope.complete_graphs(committed=False)
                if scope.failure is not None and scope.failure is not failure:
                    raise scope.failure from failure
                raise

            scope.active = False
            failures = []
            try:
                await self._finish_graph_transaction(transaction, "commit", self)
            except GraphCommittedError as error:
                failures.extend(error.failures)
            except BaseException:
                scope.fence_graphs()
                try:
                    await self._finish_graph_transaction(transaction, "rollback", self)
                except BaseException:
                    pass
                raise TransactionOutcomeUnknown() from None
            failures.extend(await scope.complete_graphs(committed=True))
            if failures:
                raise GraphCommittedError(failures)
            return result
        finally:
            scope.close()

    def _record_save_failure(self, failure):
        if self._context_transaction is not None:
            self._context_transaction.fail(failure)

    def _admit_generated_save(self, entity):
        from .context_transaction import TransactionOutcomeUnknown

        if getattr(entity, "_teaql_transaction_outcome_unknown", False):
            raise TransactionOutcomeUnknown()
        entity._entity_root.require_known_outcome()
        scope = self._context_transaction
        if scope is not None:
            scope.require_writable()
            scope.entities[id(entity)] = entity

    async def execute_graph_save(self, work, *, comment=None, prepare=None):
        try:
            if self._context_transaction is not None:
                self._context_transaction.require_writable()
            return await self._execute_graph_save(work, comment=comment, prepare=prepare)
        except BaseException as failure:
            self._record_save_failure(failure)
            raise

    async def _execute_graph_save(self, work, *, comment=None, prepare=None):
        """Run ``work(session)``; never implicitly join another root save."""
        if self._business_operation is not None and self._graph_session is None:
            return await self._business_operation.save_graph(work, comment=comment, prepare=prepare)
        from teaql.core.request_intent import MutationIntent
        from .graph_session import GraphMutationSession
        intent = MutationIntent(comment)
        guard = self._graph_save_guard.get()
        if self._graph_session is not None or (guard is not None and guard['active']):
            raise RuntimeError('independent graph save cannot re-enter an active graph; compose children explicitly')
        async with self._graph_save_lock:
            from .telemetry import RuntimeOperation, observe_runtime_operation
            # One owned operation covers physical writes, commit, audit and
            # cleanup. It starts only after admission to the existing save gate;
            # generated entities do not initialize SDKs or create manual spans.
            return await observe_runtime_operation(
                self.operation_telemetry(), RuntimeOperation('mutation', 'graph.save'),
                lambda: self._execute_graph_transaction(work, intent, GraphMutationSession, prepare))

    async def _execute_graph_transaction(self, work, intent, session_type, prepare=None):
        from .graph_session import GraphCommittedError
        provider = self.require_resource("dataService")
        scope = self._context_transaction
        begin = getattr(provider, "begin", None)
        if scope is None and not callable(begin):
            raise RuntimeError("Configured dataService does not support graph transactions")
        # Existing manual graph callbacks keep their transaction-first contract.
        # Generated graphs explicitly prepare every input before stable-ID
        # reservation and transaction admission, under the same owner/clock.
        transaction = None
        if scope is not None:
            transaction = provider
        if scope is None and prepare is None:
            transaction = await self._call_transaction_method(begin, self)
        guard = {'active': True}
        guard_token = self._graph_save_guard.set(guard)
        session = None
        delivery_failures = []
        try:
            try:
                def transaction_provider():
                    if prepare is not None:
                        return provider
                    return transaction

                session = session_type(self, transaction_provider(), intent)
                if scope is not None:
                    scope.graphs.append(session)
                if prepare is not None:
                    session._preparing = True
                    await prepare(session)
                    session._preparing = False
                    if scope is None and not session._empty_generated_plan:
                        transaction = await self._call_transaction_method(begin, self)
                        session.transaction = transaction
                        session.context._resources["dataService"] = transaction
                result = await work(session)
                session.context._mutation_policy.ensure_graph_complete()
                if scope is not None:
                    session.stage_saved_state()
                if scope is None and transaction is not None:
                    try:
                        await self._finish_graph_transaction(transaction, "commit", session.context)
                    except GraphCommittedError as error:
                        delivery_failures.extend(error.failures)
            except BaseException as failure:
                from .i18n import CheckException
                if session is not None and isinstance(failure, CheckException):
                    failure.refresh_presentation(session.context.render_checker_graph_results(
                        failure.violations, session._checker_messages,
                        (session._checker_messages.model, session._checker_origin)))
                try:
                    if scope is None and transaction is not None:
                        def transaction_context():
                            if session:
                                return session.context
                            return self

                        await self._finish_graph_transaction(transaction, "rollback", transaction_context())
                except BaseException:
                    pass  # Preserve the original operation/commit failure.
                if scope is None and session is not None:
                    await session.rolled_back()
                raise
            if scope is None:
                try:
                    await session.committed()
                except GraphCommittedError as error:
                    delivery_failures.extend(error.failures)
                if delivery_failures:
                    raise GraphCommittedError(delivery_failures)
            return result
        finally:
            if session is not None:
                if scope is None:
                    session.close()
                self._fix_evidence_last = list(session.context.last_fix_evidence())
            guard['active'] = False
            self._graph_save_guard.reset(guard_token)

    @staticmethod
    async def _call_transaction_method(method, context):
        # Select the signature before invocation. A TypeError thrown *inside*
        # a provider must not trigger a second begin/commit/rollback call.
        try:
            signature(method).bind(context)
        except TypeError:
            return await method()
        return await method(context)

    async def _finish_graph_transaction(self, transaction, operation: str, context) -> None:
        finish = getattr(transaction, operation)
        await self._call_transaction_method(finish, context)

    async def get_in_store(self, key: str) -> Optional[Any]:
        store = self.get_resource("data_store")
        if store and hasattr(store, "get"):
            return await store.get(key)
        return None

    async def put_in_store(self, key: str, value: Any, timeout_seconds: Optional[int] = None):
        store = self.get_resource("data_store")
        if store and hasattr(store, "put"):
            await store.put(key, value, timeout_seconds)

    async def clear_in_store(self, key: str):
        store = self.get_resource("data_store")
        if store and hasattr(store, "remove"):
            await store.remove(key)
        
    def register_entity(self, entity_desc: Any):
        self._entities.append(entity_desc)

    def register_entity_initializer(
        self, entity_name: str, initializer: EntityInitializer
    ) -> "UserContext":
        """Register a trusted initializer; use ``*`` for every entity type."""
        if not isinstance(entity_name, str) or not entity_name.strip() or not callable(initializer):
            raise ValueError("entity_name and callable initializer are required")
        self._entity_initializers.setdefault(entity_name, []).append(initializer)
        return self

    def initialize_entity(self, entity_name: str, entity: TEntity) -> TEntity:
        """Apply trusted initializers and bring a new entity into managed scope."""
        if not isinstance(entity_name, str) or not entity_name.strip() or entity is None:
            raise ValueError("entity_name and entity are required")
        for initializer in self._entity_initializers.get("*", []):
            initializer(self, entity)
        for initializer in self._entity_initializers.get(entity_name, []):
            initializer(self, entity)
        self._managed_entities.append(entity)
        return entity

    def managed_entities(self) -> List[Any]:
        return list(self._managed_entities)

    def with_runtime_telemetry(self, telemetry: RuntimeTelemetryInput) -> "UserContext":
        self._runtime_telemetry = validate_runtime_telemetry(telemetry)
        return self

    def with_object_storage(self, provider) -> "UserContext":
        if provider is None:
            from teaql.core.object_storage import StorageError, StorageErrorCode
            raise StorageError(StorageErrorCode.INVALID_INPUT)
        return self.insert_resource("object_storage_provider", provider)

    def with_object_storage_observer(self, observer) -> "UserContext":
        return self.insert_resource("object_storage_observer", observer)

    def object_storage(self, comment: str):
        from .object_storage import ObjectStorage
        return ObjectStorage(self, comment)

    def set_runtime_telemetry(self, telemetry: RuntimeTelemetryInput) -> None:
        self.with_runtime_telemetry(telemetry)

    def runtime_telemetry(self) -> RuntimeTelemetryAdapter:
        return self._runtime_telemetry

    def operation_telemetry(self):
        """Observe local runtime operations without replacing the installed SPI."""
        from .logging import RuntimeLogTelemetry
        return RuntimeLogTelemetry(self._runtime_telemetry, self._runtime_logger)

    def set_id_set_store(self, store: Any) -> None:
        if store is None:
            raise ValueError("ID set store must not be None")
        self._id_set_store = store

    def id_set_store(self) -> Any:
        return self._id_set_store

    def observe_id_set(self, plan: str, accuracy: str = "UNKNOWN", count: int = 0) -> None:
        self._id_set_plan = plan
        self._id_set_count_accuracy = accuracy
        self._id_set_count = count

    def id_set_plan(self) -> str:
        return self._id_set_plan

    def id_set_count(self) -> tuple[int, str]:
        return self._id_set_count, self._id_set_count_accuracy
        
    def all_entities(self) -> List[Any]:
        return self._entities
        
    def add_initial_graph(self, graph_node: Any):
        self._initial_graphs.append(graph_node)
        
    def initial_graphs(self) -> List[Any]:
        return self._initial_graphs

    def add_root_graph(self, graph_node: Any):
        self._root_graphs.append(graph_node)

    def root_graphs(self) -> List[Any]:
        return self._root_graphs

    def with_metadata(self, metadata: Any) -> 'UserContext':
        self._metadata = metadata
        return self

    def insert_resource(self, resource_type: str, resource: Any):
        if self._business_operation is not None and resource_type in ('dataService', 'schema_provider', 'active_root'):
            raise RuntimeError('business operation cannot change its database participant')
        if resource_type == "dataService" and self._context_transaction is not None:
            raise RuntimeError("cannot replace the data service of a transaction context")
        inferred_schema = None
        def validate_resource(resource, inferred_schema):
            if resource_type == "request_policy":
                resource = validate_request_policy(resource)
                return resource, inferred_schema
            if resource_type == "checker_registry":
                resource = validate_checker_registry(resource)
                return resource, inferred_schema
            if resource_type == "schema_provider":
                resource = validate_schema_capability(resource)
                return resource, inferred_schema
            if (resource_type == "dataService" and not self._explicit_schema_provider
                          and isinstance(resource, SchemaCapability)):
                inferred_schema = validate_schema_capability(resource)
                return resource, inferred_schema
            return resource, inferred_schema

        resource, inferred_schema = validate_resource(resource, inferred_schema)
        self._resources[resource_type] = resource
        def register_schema():
            if resource_type == "schema_provider":
                self._explicit_schema_provider = True
                return
            if resource_type == "dataService" and not self._explicit_schema_provider:
                def apply_inferred_schema():
                    if inferred_schema is None:
                        self._resources.pop("schema_provider", None)
                        return
                    self._resources["schema_provider"] = inferred_schema

                apply_inferred_schema()

        register_schema()
        return self

    def get_resource(self, resource_type: str) -> Optional[Any]:
        if resource_type == "dataService":
            if self._business_operation is not None:
                self._business_operation.require_active()
            if self._context_transaction is not None:
                self._context_transaction.require_access()
        return self._resources.get(resource_type)

    def require_resource(self, resource_type: str) -> Any:
        res = self.get_resource(resource_type)
        if res is None:
            raise Exception(f"Resource {resource_type} not found")
        return res

    def prepare_query(self, query: Any) -> Any:
        """Clone a query graph and apply trusted policy once to every query node."""
        from teaql.core.request_intent import QueryIntent
        intent = QueryIntent.from_query(query)
        prepared_root = deepcopy(query)
        policy = self.get_resource("request_policy")
        if policy is None:
            return prepared_root

        def resolve_apply_policy():
            if callable(policy):
                return policy
            return policy.apply

        apply_policy = resolve_apply_policy()

        prepared_nodes: Dict[int, Any] = {}

        def prepare_node(node: Any) -> Any:
            if node is None:
                return None
            existing = prepared_nodes.get(id(node))
            if existing is not None:
                return existing
            replacement = apply_policy(node)
            def resolve_prepared():
                if replacement is None:
                    return node
                return replacement

            prepared = resolve_prepared()
            prepared_nodes[id(node)] = prepared
            prepared_nodes[id(prepared)] = prepared

            for relation in getattr(prepared, "relations", ()):
                relation.query = prepare_node(relation.query)
            for aggregate in getattr(prepared, "relation_aggregates", ()):
                aggregate.query = prepare_node(aggregate.query)
            for grouping in getattr(prepared, "object_group_bys", ()):
                grouping.query = prepare_node(grouping.query)
            for facet in getattr(prepared, "facets", ()):
                facet.query = prepare_node(facet.query)
            children = getattr(prepared, "child_enhancements", None)
            if children is not None:
                prepared.child_enhancements = [prepare_node(child) for child in children]
            return prepared

        result = prepare_node(prepared_root)
        result.comment_text = intent.comment
        result.purpose_text = intent.purpose
        return result

    def prepare_query_request(self, request):
        request.validate()
        query = deepcopy(request.query)
        query.comment_text = request.intent.comment
        query.purpose_text = request.intent.purpose
        return request.with_query(self.prepare_query(query))

    def set_user_identifier(self, identifier: str):
        self._user_identifier = identifier

    def user_identifier(self) -> str:
        return self._user_identifier

    def with_user_identifier(self, identifier: str) -> 'UserContext':
        self._user_identifier = identifier
        return self

    def set_user_identifier_option(self, identifier: Optional[str]):
        if identifier is not None:
            self._user_identifier = identifier
            return
        self._user_identifier = ""

    def with_user_identifier_option(self, identifier: Optional[str]) -> 'UserContext':
        self.set_user_identifier_option(identifier)
        return self

    def timezone(self) -> Optional[str]:
        return self.get_resource("timezone")

    def set_timezone(self, tz: str):
        self.insert_resource("timezone", tz)

    def with_timezone(self, tz: str) -> 'UserContext':
        self.set_timezone(tz)
        return self

    def trace_id(self) -> Optional[str]:
        return self.get_resource("trace_id")

    def set_trace_id(self, trace_id: str):
        self.insert_resource("trace_id", trace_id)

    def with_trace_id(self, trace_id: str) -> 'UserContext':
        self.set_trace_id(trace_id)
        return self

    def with_module(self, module: Any) -> 'UserContext':
        if hasattr(module, 'apply_to'):
            module.apply_to(self)
        return self

    def install(self, module: Any) -> 'UserContext':
        """Install a passive runtime manifest without changing database schemas."""
        return self.with_module(module)

    def set_initial_graphs(self, graphs: List[Any]):
        self._initial_graphs = graphs

    def set_metadata(self, metadata: Any):
        self._metadata = metadata

    def with_entity_registry(self, registry: Any) -> 'UserContext':
        self.insert_resource("entity_registry", registry)
        return self

    def set_entity_registry(self, registry: Any):
        self.insert_resource("entity_registry", registry)

    def with_entity_data_service_behavior_registry(self, registry: Any) -> 'UserContext':
        self.insert_resource("entity_data_service_behavior_registry", registry)
        return self

    def set_entity_data_service_behavior_registry(self, registry: Any):
        self.insert_resource("entity_data_service_behavior_registry", registry)

    def with_request_policy(self, policy: RequestPolicyInput) -> 'UserContext':
        self.insert_resource("request_policy", validate_request_policy(policy))
        return self

    def set_request_policy(self, policy: RequestPolicyInput):
        self.with_request_policy(policy)

    def clear_request_policy(self):
        self._resources.pop("request_policy", None)

    def with_checker_registry(self, registry: CheckerRegistry) -> 'UserContext':
        self.insert_resource("checker_registry", validate_checker_registry(registry))
        return self

    def set_checker_registry(self, registry: CheckerRegistry):
        self.with_checker_registry(registry)

    def with_custom_event_sink(self, sink: SafeAuditEventSink) -> 'UserContext':
        return self.with_app_audit_event_sink(sink)

    def set_custom_event_sink(self, sink: SafeAuditEventSink):
        self.with_app_audit_event_sink(sink)

    def initialize_audit(self, raw_sink: Any, app_sink: Any = None) -> 'UserContext':
        """Compatibility entry point for generated applications."""
        checked_app_sink = None
        if not (app_sink is None):
            checked_app_sink = validate_safe_audit_sink(app_sink)
        self._set_standard_audit_sink(raw_sink)
        self._app_audit_sink = checked_app_sink
        return self

    def configure_audit_policy(self, entity: str, mask_fields: List[str],
                               value_max_len: Optional[int] = None) -> 'UserContext':
        descriptor = self.entity(entity)
        if descriptor is not None:
            descriptor.audit_mask_fields(mask_fields)
            descriptor.audit_value_max_len(value_max_len)
        return self

    def with_internal_id_allocator(self, allocator: InternalIdAllocator) -> 'UserContext':
        """Install ID allocation independently of the query/mutation provider."""
        self._internal_id_allocator = validate_internal_id_allocator(allocator)
        return self

    def internal_id_allocator(self) -> Optional[InternalIdAllocator]:
        return self._internal_id_allocator

    def with_internal_id_generator(self, gen: InternalIdAllocator) -> 'UserContext':
        """Compatibility spelling; synchronous generate_id providers are unsupported."""
        return self.with_internal_id_allocator(gen)

    def set_internal_id_generator(self, gen: InternalIdAllocator):
        self.with_internal_id_allocator(gen)

    def with_business_id_profile_factory(self, factory: Any) -> 'UserContext':
        if factory is None or not callable(getattr(factory, "create", None)):
            raise TypeError("business ID profile factory must provide create()")
        return self.insert_resource("business_id_profile_factory", factory)

    def with_business_id_key_provider(self, provider: Any) -> 'UserContext':
        if provider is None or not callable(getattr(provider, "current_key", None)):
            raise TypeError("business ID key provider must provide current_key()")
        return self.insert_resource("business_id_key_provider", provider)

    def with_business_id_service(self, service: Any) -> 'UserContext':
        if service is None or not callable(getattr(service, "ensure", None)):
            raise TypeError("business ID service must provide ensure()")
        return self.insert_resource("business_id_service", service)

    async def ensure_business_id(
        self, definition: Any, domain_root_key: str, aggregate_type: str, slot: Any
    ) -> Any:
        service = self.require_resource("business_id_service")
        return await service.ensure(
            self, definition, domain_root_key, aggregate_type, slot
        )

    def with_schema_provider(self, provider: SchemaCapability) -> 'UserContext':
        if self._business_operation is not None:
            raise RuntimeError('business operation cannot change its database participant')
        self._resources["schema_provider"] = validate_schema_capability(provider)
        self._explicit_schema_provider = True
        return self

    def set_schema_provider(self, provider: SchemaCapability):
        self.with_schema_provider(provider)

    async def ensure_schema(self):
        if self._business_operation is not None:
            raise RuntimeError('schema changes are not business transaction participants')
        provider = self.get_resource("schema_provider")
        if provider:
            from ._schema_capability import SCHEMA_CAPABILITY
            await provider._ensure_schema(self, SCHEMA_CAPABILITY)
            for bootstrap in self.get_resource("_teaql_generated_bootstraps") or ():
                await bootstrap(self)
            return
        raise Exception("missing schema provider")

    def with_language(self, language: Any) -> 'UserContext':
        self.set_locale_code(language)
        return self

    def set_language(self, language: Any):
        self.set_locale_code(language)

    def set_language_code(self, code: str):
        self.set_locale_code(code)

    def set_locale_code(self, code: str):
        from .i18n import Locale
        locale = Locale.parse(code)
        self.insert_resource("locale", locale)
        return self

    def install_i18n_catalog(self, catalog: Any):
        if catalog is None: raise ValueError("catalog is required")
        self.insert_resource("i18n_catalog", catalog)
        return self

    def i18n_catalog(self):
        from .i18n import I18nCatalog
        return self.get_resource("i18n_catalog") or I18nCatalog.builtin()

    def install_checker_message_catalog(self, source):
        from .checker_message_catalog import CheckerMessageCatalog
        catalog = CheckerMessageCatalog.from_json(source)
        self._checker_message_catalog = catalog
        return self

    def install_checker_presentation_model(self, model):
        from .checker_message_presentation import CheckerPresentationModel
        if not isinstance(model, CheckerPresentationModel):
            raise TypeError("Checker presentation model is required")
        self._checker_presentation_model = model
        return self

    def install_checker_message_renderer(self, renderer):
        if not callable(renderer):
            raise TypeError("Checker renderer must be callable")
        self._checker_message_renderer = renderer
        return self

    def install_checker_message_warning(self, sink):
        if not callable(sink):
            raise TypeError("Checker warning sink must be callable")
        self._checker_message_warning = sink
        return self

    def capture_checker_messages(self):
        from .checker_messages import CheckerMessageConfiguration
        from .i18n import Locale
        return CheckerMessageConfiguration(self._checker_presentation_model, self._checker_message_catalog,
            self.i18n_catalog(), Locale.parse(self.language()), self._checker_message_renderer, self._checker_message_warning)

    def translate_check_results_from(self, origin, results):
        from .checker_messages import bind_origin
        config = self.capture_checker_messages()
        results[:] = bind_origin(results, config.model, origin)
        return self.translate_check_results(results)

    def render_checker_graph_results(self, results, config, origin):
        from .checker_privacy import clone, translate
        if type(self).translate_check_results is not UserContext.translate_check_results:
            return list(results)  # A customer's explicit Context hook stays authoritative.
        warnings, owned = set(), [clone(result) for result in results]
        for result in owned:
            translate(config.legacy, result, config.locale, natural_config=config,
                warnings=warnings, natural_origin=origin, resolve=self.entity, owner=origin[1])
        return owned

    def _validate_generated_graph_input(self, origin, validate):
        """Render the completed early-validation path before graph admission.

        The generated root supplies its type explicitly, including when only
        a child is writable. Configuration is invocation-local; no object graph
        or Context state is retained by a violation.
        """
        from .i18n import CheckException
        configuration = self.capture_checker_messages()
        try:
            return validate()
        except CheckException as failure:
            failure.refresh_presentation(self.render_checker_graph_results(
                failure.violations, configuration, (configuration.model, origin)))
            raise

    def generate_id(self, entity: str) -> Optional[int]:
        raise RuntimeError("synchronous generate_id is unsupported; use an async InternalIdAllocator")

    async def next_id(self, entity: str) -> int:
        """Reserve identity before creation; never fall back after allocator failure."""
        if not isinstance(entity, str) or not entity.strip():
            raise ValueError("an entity name is required for ID allocation")
        allocator = self._internal_id_allocator
        if allocator is None:
            allocator = self.require_resource("dataService")
        allocate = getattr(allocator, "next_id", None)
        if not callable(allocate) or not iscoroutinefunction(allocate):
            raise TypeError("ID allocation requires an async next_id capability")
        identity = await allocate(entity)
        if type(identity) is not int or not 0 < identity < 2**64:
            raise ValueError("ID allocator must return a positive unsigned-64 identity")
        return identity

    def entity(self, name: str) -> Optional[Any]:
        if self._metadata and hasattr(self._metadata, "entity"):
            return self._metadata.entity(name)
        for e in self._entities:
            if getattr(e, "_name", None) == name:
                return e
        return None

    def require_entity(self, name: str) -> Any:
        e = self.entity(name)
        if e is None:
            raise Exception(f"MissingEntity: {name}")
        return e

    def insert_named_resource(self, name: str, resource: Any):
        if "named_resources" not in self._resources:
            self._resources["named_resources"] = {}
        self._resources["named_resources"][name] = resource

    def get_named_resource(self, name: str) -> Optional[Any]:
        return self._resources.get("named_resources", {}).get(name)

    def require_named_resource(self, name: str) -> Any:
        res = self.get_named_resource(name)
        if res is None:
            raise Exception(f"MissingResource: {name}")
        return res

    def put_local(self, key: str, value: Any):
        if "locals" not in self._resources:
            self._resources["locals"] = {}
        self._resources["locals"][key] = value

    def local(self, key: str) -> Optional[Any]:
        return self._resources.get("locals", {}).get(key)

    def remove_local(self, key: str) -> Optional[Any]:
        return self._resources.get("locals", {}).pop(key, None)

    def has_entity_data_service(self, entity: str) -> bool:
        registry = self.get_resource("entity_registry")
        in_registry = registry and hasattr(registry, "contains") and registry.contains(entity)
        return bool(in_registry or self.entity(entity))

    def entity_data_service_behavior(self, entity: str) -> Optional[Any]:
        registry = self.get_resource("entity_data_service_behavior_registry")
        if registry and hasattr(registry, "behavior"):
            return registry.behavior(entity)
        return None

    def has_checker(self, entity: str) -> bool:
        registry = self.get_resource("checker_registry")
        return bool(registry and registry.checker(entity))

    def check_and_fix_record(self, entity: str, record: Any):
        self.check_and_fix_record_at(entity, record, None)

    def _validate_mutation_fields(self, entity: str, record: Any, location: Any = None):
        """Generated preparation checks raw Ledger keys before materialization."""
        from .canonical_fields import validate_canonical_fields
        validate_canonical_fields(self, entity, record, location)

    def _validate_context_root_input(self, entity, field, expected_type, action,
                                     original, current, pending):
        """Generated graph admission; no provider, clock, policy or mutation."""
        from .context_roots import validate_input
        validate_input(self, entity, field, expected_type, action, original, current, pending)

    def check_and_fix_record_at(self, entity: str, record: Any, location: Any):
        from .context_fix import ContextFix
        with ContextFix.scope(self, entity, record, location):
            return self._check_and_fix_record_at(entity, record, location)

    def _check_and_fix_record_at(self, entity: str, record: Any, location: Any):
        from .scalar_validation import finite_scalar_results, integral_scalar_results, pending_reference_values
        from .checker_privacy import _CheckBatch, capture
        from .i18n import CheckException
        from .checker_messages import bind_origin
        checker_messages = self.capture_checker_messages()
        self._validate_mutation_fields(entity, record, location)
        before_scope = capture(record, self.entity, entity)
        descriptor = self.entity(entity)
        pending = pending_reference_values(self, descriptor, record)
        registry = self.get_resource("checker_registry")
        results = []
        checker = None
        if registry:
            checker = registry.checker(entity)
        if checker is not None:
            if not isinstance(checker, Checker):
                raise TypeError("checker registry returned an object without check_and_fix")
            try:
                checker.check_and_fix(self, record, location, results)
            except CheckException as error:
                # Do not retain a raw custom exception as cause/context. The
                # safe replacement is raised after leaving this except block.
                results.extend(error.violations)
        self._validate_mutation_fields(entity, record, location)
        # Customer Fix may repair an input or introduce a different value. The
        # portable representation check therefore runs last, even when no
        # customer/generated checker is installed for this entity.
        still_pending = pending_reference_values(self, descriptor, record)
        pending = {name: value for name, value in pending.items() if still_pending.get(name) is value}
        results.extend(finite_scalar_results(descriptor, record, location))
        results.extend(integral_scalar_results(descriptor, record, location, pending_references=pending))
            
        if results:
            after_scope = capture(record, self.entity, entity)
            results = _CheckBatch(bind_origin(results, checker_messages.model, entity), entity,
                tuple(a + b for a, b in zip(before_scope, after_scope)), checker_messages)
            try:
                self.translate_check_results(results)
            finally:
                results.scope = ((), ())
            raise CheckException(results)

    def check_and_fix_mutation(self, mutation: Any):
        from .context_fix import ContextFix
        from teaql.core.mutation_version import validate_mutation_versions
        validate_mutation_versions(mutation)
        entity, record = getattr(mutation, "entity", None), getattr(mutation, "values", None)
        if not entity or record is None:
            return self._check_and_fix_mutation(mutation)
        operation = type(mutation).__name__.replace("Command", "").lower()
        with ContextFix.scope(self, entity, record, operation=operation,
                              old_values=getattr(mutation, "old_values", None)):
            return self._check_and_fix_mutation(mutation)

    def _check_and_fix_mutation(self, mutation: Any):
        """Run generated fixes and checks before a mutation reaches a provider."""
        from teaql.core.mutation_version import validate_mutation_versions
        from .checker_privacy import _CheckBatch, capture
        from .i18n import CheckException
        validate_mutation_versions(mutation)
        entity = getattr(mutation, "entity", None)
        record = getattr(mutation, "values", None)
        if not entity or record is None:
            return
        old_scope = capture(getattr(mutation, "old_values", None), self.entity, entity)
        owns_fix_time = self.get_resource("fix_time") is None
        if owns_fix_time:
            self.insert_resource("fix_time", self.business_time())
            self.begin_fix_evidence()
        self.insert_resource("fix_operation", type(mutation).__name__.replace("Command", "").lower())
        try:
            failure = None
            try:
                self.check_and_fix_record(entity, record)
            except CheckException as error:
                after_old_scope = capture(getattr(mutation, "old_values", None), self.entity, entity)
                scope = tuple(a + b for a, b in zip(old_scope, after_old_scope))
                if not any(scope):
                    raise  # The record-level boundary already produced a safe error.
                results = _CheckBatch(error.violations, entity, scope)
                try:
                    self.translate_check_results(results)
                finally:
                    results.scope = ((), ())
                failure = CheckException(results)
            if failure is not None:
                # Leave the raw catch scope before raising; do not chain it.
                raise failure from None
            validate_mutation_versions(mutation)
        finally:
            if owns_fix_time:
                self._resources.pop("fix_time", None)
                self.finish_fix_evidence()
            self._resources.pop("fix_operation", None)

    def _validate_required_mutation_input(self, mutation: Any, *, parent_field=None):
        """Reject missing input before stable-ID allocation does any I/O.

        This narrow admission check never replaces Checker/Fix, policy review
        or transactional validation. Generated defaults and a cascade's known
        parent association are resolved by those later stages, not fabricated
        here. It reads canonical model keys from trusted schema metadata.
        """
        from teaql.core.mutation import InsertCommand, UpdateCommand
        from teaql.core.mutation_version import validate_mutation_versions
        from .i18n import CheckException, CheckResult, ObjectLocation
        validate_mutation_versions(mutation)
        if not isinstance(mutation, (InsertCommand, UpdateCommand)):
            return
        descriptor = self.entity(mutation.entity)
        if descriptor is None:
            return  # The authoritative checker/provider still validates it.
        inserting = isinstance(mutation, InsertCommand)
        values = mutation.values
        results = []
        for prop in getattr(descriptor, "properties", ()):
            if prop.nullable or prop._is_id or prop._is_version:
                continue
            if (inserting and prop.generated_on_insert) or (
                    not inserting and prop.generated_on_update):
                continue
            if prop.name == parent_field:
                continue  # A concrete parent object will supply its reserved ID.
            present = prop.name in values
            value = values.get(prop.name)
            def resolve_is_null():
                if hasattr(value, 'is_null'):
                    return value.is_null()
                return value is None

            is_null = resolve_is_null()
            if (inserting and not present) or (present and is_null):
                results.append(CheckResult("required", ObjectLocation().property(prop.name),
                                           entity_type=mutation.entity))
        if results:
            from .checker_privacy import _CheckBatch, capture
            from .checker_messages import bind_origin
            configuration = self.capture_checker_messages()
            results = _CheckBatch(bind_origin(results, configuration.model, mutation.entity),
                mutation.entity, capture(values, self.entity, mutation.entity), configuration)
            try:
                self.translate_check_results(results)
            finally:
                results.scope = ((), ())
            raise CheckException(results)

    def _check_and_fix_mutation_input(self, mutation: Any, *, deferred_fields=()):
        """Generated graph preparation, before IDs exist; not a write bypass.

        Business-ID fields are assigned by their separate allocator after every
        node's ordinary input has passed. Only their generated required checks
        may wait; final generated planning validates their resolved values
        without executing the customer's Checker/Fix a second time.
        No placeholder ID or business value is invented here.
        """
        from teaql.core.mutation import InsertCommand
        from .i18n import CheckException
        deferred = frozenset(deferred_fields)
        if not isinstance(mutation, InsertCommand) or not deferred:
            self.check_and_fix_mutation(mutation)
            return
        descriptor = self.entity(mutation.entity)
        allowed = {prop.name for prop in getattr(descriptor, "properties", ())
                   if prop.generated_on_insert and not prop._is_id and not prop._is_version}
        if not deferred <= allowed:
            raise ValueError("deferred field must be a generated insert default")
        try:
            self.check_and_fix_mutation(mutation)
        except CheckException as error:
            remaining = [item for item in error.violations
                         if not (item.rule_id.lower() == "required" and item.location.model_path in deferred)]
            if remaining:
                raise CheckException(remaining) from error

    def with_business_clock(self, clock: BusinessClock) -> 'UserContext':
        if clock is None or not callable(getattr(clock, "now", None)):
            raise TypeError("business clock must provide now()")
        self._business_clock = clock
        return self

    def business_time(self) -> datetime:
        """Return the date-time used by business logic."""
        return self._business_clock.now()

    def business_date(self) -> date:
        """Derive a date from the same context-owned business clock."""
        return self.business_time().date()

    def mark_mutation_checked(self, mutation: Any) -> None:
        self._checked_mutations.add(id(mutation))

    def consume_mutation_checked(self, mutation: Any) -> bool:
        key = id(mutation)
        if key not in self._checked_mutations:
            return False
        self._checked_mutations.remove(key)
        return True

    def translate_check_results(self, results: Any):
        from .checker_privacy import translate
        from .checker_messages import bind_origin
        configuration = getattr(results, "configuration", None) or self.capture_checker_messages()
        warnings = set()
        owner = getattr(results, "owner", None)
        for r in results:
            if owner and not hasattr(r, "_natural_presentation"):
                r._natural_presentation = bind_origin([r], configuration.model, owner)[0]._natural_presentation
            translate(self.i18n_catalog(), r, self.language(), resolve=self.entity,
                      owner=owner, scope=getattr(results, "scope", ((), ())), natural_config=configuration, warnings=warnings)
        return results

    async def send_audit_event(self, event: Any):
        descriptor = self.entity(event.entity)
        def resolve_mask_fields():
            if descriptor:
                return getattr(descriptor, 'audit_mask_fields_val', [])
            return []

        mask_fields = resolve_mask_fields()
        max_len = None
        if descriptor:
            max_len = getattr(descriptor, 'audit_value_max_len_val', None)
        safe_event = event.safe(mask_fields, max_len)
        if self._graph_session is not None:
            self._graph_session.queue_audit(event, safe_event)
            return
        if self._audit_journal is not None:
            self._audit_journal.queue(event, safe_event)
            return
        await self._deliver_audit_event(event, safe_event)

    async def _deliver_audit_event(self, event: Any, safe_event: Any):
        from .audit import deliver
        from .telemetry import RuntimeOperation, start_runtime_operation
        descriptor = self.entity(event.entity)
        def mask_fields():
            if descriptor:
                return getattr(descriptor, 'audit_mask_fields_val', [])
            return []

        def max_audit_length():
            if descriptor:
                return getattr(descriptor, 'audit_value_max_len_val', None)
            return None

        logging_event = event._runtime_log_safe(
            mask_fields(),
            max_audit_length())
        scope = start_runtime_operation(self.operation_telemetry(), RuntimeOperation(
            "audit", f"{event.entity}.audit", {
                "teaql.entity.type": event.entity,
                "teaql.mutation.kind": event.kind.value,
                "teaql.audit.changed_field_count": len(event.changes),
            },
        ))
        try:
            failures = []
            if self._standard_audit_sink is not None:
                try:
                    await deliver(self._standard_audit_sink, "on_event", self, event)
                except BaseException as error:
                    failures.append(error)
            if self._app_audit_sink is not None:
                try:
                    await deliver(self._app_audit_sink, "on_safe_event", self, safe_event)
                except BaseException as error:
                    failures.append(error)
            if failures:
                raise failures[0]
            try:
                self._runtime_logger.write('INFO', 'audit.' + logging_event.kind.value, 'TeaQL audit event',
                    category='AUDIT', outcome='success', entity=logging_event.entity,
                    entity_id=str(logging_event.entity_id),
                    fields=[{'field': item.field, 'value': item.value, 'masked': item.masked,
                             'truncated': item.truncated} for item in logging_event.fields],
                    trace_chain=[str(node) for node in logging_event.trace_chain])
            except Exception:
                from .logging import _failure
                _failure('log_write_failed', self._runtime_logger.log_name)
            scope.success()
        except BaseException as error:
            scope.failure(error)
            raise

    def _set_standard_audit_sink(self, sink: Any):
        self._standard_audit_sink = sink

    def with_app_audit_event_sink(self, sink: SafeAuditEventSink) -> 'UserContext':
        self._app_audit_sink = validate_safe_audit_sink(sink)
        return self

    def with_mutation_policy_registry(self, registry: Any) -> 'UserContext':
        if registry is None or not callable(getattr(registry, "resolve", None)):
            raise TypeError("mutation policy registry must expose resolve(request_key)")
        self._mutation_policy.registry = registry
        return self

    def with_mutation_policy_approval_provider(self, provider: Any) -> 'UserContext':
        if provider is None or not callable(getattr(provider, "find_approval", None)):
            raise TypeError(
                "mutation policy approval provider must expose find_approval(identity)"
            )
        self._mutation_policy.approval_provider = provider
        return self

    def with_mutation_governance_sink(self, sink: Any) -> 'UserContext':
        if sink is None or not callable(getattr(sink, "on_warning", None)):
            raise TypeError("mutation governance sink must expose on_warning(context, event)")
        self._mutation_policy.warning_sink = sink
        return self

    def current_mutation_governance(self):
        return self._mutation_policy.current

    def review_mutation_plan(self, plan: Any):
        return self._mutation_policy.review(self, plan)

    def preflight_mutation(self, mutation: Any) -> None:
        """Check/fix and snapshot one operation for whole-graph policy review."""
        self.check_and_fix_mutation(mutation)
        self._mutation_policy.record_preflight(mutation)
        if self._graph_session is not None:
            from .log_privacy import _MutationIntentPrivacy
            session = self._graph_session
            session._intent_privacy = session._intent_privacy.merge(
                _MutationIntentPrivacy.capture(mutation, self.entity))

    def mutation_policy_execution(self, request: Any):
        """Provider boundary scope; entered after validation and before mutation."""
        self._require_mutation_invocation()
        scope = self._mutation_policy.enter_mutation(self, request)
        try:
            if self._graph_session is not None:
                self._graph_session._generated.validate()
        except BaseException:
            import sys
            scope.__exit__(*sys.exc_info())
            raise
        return scope

    def _require_mutation_invocation(self):
        if self._business_operation is not None:
            self._business_operation.require_active()
            if self._graph_session is None:
                raise RuntimeError('business mutations require an explicit graph save')
        if self._audit_journal is not None:
            self._audit_journal.require_active()
        if self._graph_session is not None:
            self._graph_session._require_active()
            if self._graph_session._preparing:
                raise RuntimeError("graph preparation cannot execute provider mutations")
            if self._graph_session._empty_generated_plan:
                raise RuntimeError("a sealed empty graph cannot execute provider mutations")
            return
        guard = self._graph_save_guard.get()
        if guard is not None and guard['active']:
            raise RuntimeError('mutation within an active graph requires its explicit session context')

    def with_sql_log_options(self, options: 'SqlLogOptions') -> 'UserContext':
        self.insert_resource("sql_log_options", options)
        return self

    def set_sql_log_options(self, options: 'SqlLogOptions'):
        self.insert_resource("sql_log_options", options)

    def sql_log_options(self) -> 'SqlLogOptions':
        opts = self.get_resource("sql_log_options")
        if not opts:
            opts = SqlLogOptions.all()
            self.insert_resource("sql_log_options", opts)
        return opts

    def with_diagnostic_sql_log_sink(self, sink: 'DiagnosticSqlLogSink') -> 'UserContext':
        self.insert_resource("diagnostic_sql_log_sink", sink)
        return self

    def set_diagnostic_sql_log_sink(self, sink: Optional['DiagnosticSqlLogSink']):
        self.insert_resource("diagnostic_sql_log_sink", sink)

    def enable_select_sql_log(self):
        self.set_sql_log_options(SqlLogOptions.select_only())
        self.clear_sql_logs()

    def enable_mutation_sql_log(self):
        self.set_sql_log_options(SqlLogOptions.mutation_only())
        self.clear_sql_logs()

    def enable_all_sql_log(self):
        self.set_sql_log_options(SqlLogOptions.all())
        self.clear_sql_logs()

    def disable_sql_log(self):
        self.set_sql_log_options(SqlLogOptions.disabled())
        self.clear_sql_logs()

    def disable_select_sql_log(self):
        options = self.sql_log_options()
        self.set_sql_log_options(SqlLogOptions(False, options.mutation))

    def disable_mutation_sql_log(self):
        options = self.sql_log_options()
        self.set_sql_log_options(SqlLogOptions(options.select, False))

    def sql_logs(self) -> List['SqlLogEntry']:
        return self._resources.get("sql_logs", [])

    def clear_sql_logs(self):
        self._resources["sql_logs"] = []

    def data_service_internal(self, entity: str) -> Any:
        # Returns internal data service for entity
        registry = self.get_resource("entity_registry")
        if registry and hasattr(registry, "get_internal_service"):
            return registry.get_internal_service(entity)
        return None

    def entity_data_service(self, entity: str) -> Any:
        return self.data_service_internal(entity)

    def language(self) -> Any:
        from .i18n import Locale
        return self.get_resource("locale") or Locale.ENGLISH

    def record_metadata_log(self, metadata: Any):
        self._record_metadata_log(metadata)

    def _record_metadata_log(self, metadata: Any, *, intent_source=None, intent_values=(), intent_privacy=None):
        """Internal statement plumbing: source bindings never reach sinks/buffers."""
        op = SqlLogOperation.Select
        op_str = str(getattr(metadata, 'operation', '')).lower()
        def sql_operation(op):
            if 'insert' in op_str:
                return SqlLogOperation.Insert
            if 'update' in op_str:
                return SqlLogOperation.Update
            if 'delete' in op_str:
                return SqlLogOperation.Delete
            if 'recover' in op_str:
                return SqlLogOperation.Recover
            return op

        op = sql_operation(op)
        logging_enabled = self.sql_log_options().enabled_for(op)
        writer = getattr(self._runtime_telemetry, 'record_diagnostic', None)
        correlation = getattr(metadata, '_sql_correlation', None)
        if not logging_enabled and not (writer and correlation):
            return

        started_at = getattr(metadata, 'started_at', datetime.now())
        ended_at = getattr(metadata, 'ended_at', started_at)
        entry = SqlLogEntry(
            operation=op,
            comment=getattr(metadata, 'comment', None),
            purpose=getattr(metadata, 'purpose', None),
            audit_reason=getattr(metadata, 'audit_reason', None),
            trace_path=list(getattr(metadata, 'trace_chain', [])),
            trace_chain=tuple(getattr(metadata, 'request_trace_chain', ())),
            mutation_lineage=tuple(getattr(metadata, 'mutation_lineage', ())),
            sql=getattr(metadata, 'parameterized_sql', ''),
            params=list(getattr(metadata, 'parameters', [])),
            debug_sql=getattr(metadata, 'debug_query', '') or '',
            pretty_sql=getattr(metadata, 'debug_query', '') or '',
            database_kind=getattr(metadata, 'database_kind', None),
            parameter_log_policies=getattr(metadata, 'parameter_log_policies', None),
            sql_origin=getattr(metadata, 'sql_origin', None),
            execution_outcome=getattr(metadata, 'execution_outcome', None),
            telemetry_correlation=correlation,
            started_at=started_at,
            ended_at=ended_at,
            elapsed=ended_at - started_at,
            result_count=getattr(metadata, 'result_count', None),
            result_type=None,
            affected_rows=getattr(metadata, 'affected_rows', None),
            result_summary=""
        )
        def set_summary():
            if entry.result_count is not None:
                entry.result_summary = f"{entry.result_count} rows returned"
                return
            if entry.affected_rows is not None:
                entry.result_summary = f"{entry.affected_rows} rows affected"

        set_summary()

        from .log_privacy import sql_log_projection
        if writer and correlation:
            try:
                import json
                safe = sql_log_projection(entry, _intent_source=intent_source, _intent_values=intent_values,
                    _intent_privacy=intent_privacy, _allow_plaintext=False)
                def nodes(source):
                    return json.dumps([{'kind': getattr(node, 'kind', ''), 'name': getattr(node, 'name', ''),
                        'detail': getattr(node, 'comment', '')} for node in source])
                def disclosure_mode():
                    if not getattr(safe, 'omission_reason', None):
                        return 'masked'
                    return 'omitted'

                def operation_name():
                    if op == SqlLogOperation.Select:
                        return 'select'
                    return op.name.lower()

                attributes = {
                    'teaql.sql.debug': safe.debug_sql, 'teaql.sql.log_mode': disclosure_mode(),
                    'teaql.sql.operation': operation_name(),
                    'teaql.sql.outcome': safe.execution_outcome or 'unknown', 'teaql.sql.elapsed_us': int(safe.elapsed.total_seconds() * 1000000),
                    'teaql.intent.comment': safe.comment or safe.audit_reason or '', 'teaql.intent.purpose': safe.purpose or '',
                    'teaql.trace_chain': nodes(safe.trace_chain), 'teaql.trace_path': nodes(safe.trace_path), 'teaql.mutation_lineage': nodes(safe.mutation_lineage)
                }
                if safe.result_count is not None:
                    attributes['teaql.sql.result_count'] = safe.result_count
                if safe.affected_rows is not None:
                    attributes['teaql.sql.affected_rows'] = safe.affected_rows
                writer(attributes, correlation)
            except Exception:
                pass
        if not logging_enabled:
            return
        entry = sql_log_projection(entry, _intent_source=intent_source, _intent_values=intent_values,
                                   _intent_privacy=intent_privacy)
        logs = self.sql_logs()
        logs.append(entry)
        self._resources["sql_logs"] = logs
        self._write_diagnostic_sql_log(entry)
        buf = self.get_resource("UnifiedLogBuffer")
        if buf:
            buf.entries.append(UnifiedLogEntry(
                timestamp=entry.started_at,
                user_identifier=self.user_identifier(),
                trace_chain=entry.trace_path,
                payload=LogPayload.Sql(entry)
            ))

    def record_sql_log(self, operation: Any, query: Any, started_at: Any, ended_at: Any, elapsed: Any, result_count: Any = None, affected_rows: Any = None):
        if not self.sql_log_options().enabled_for(operation):
            return
            
        # Projection renders only safe values. Never materialize plaintext first.
        debug_sql = ''
        
        entry = SqlLogEntry(
            operation=operation,
            comment=None,
            purpose=None,
            audit_reason=None,
            trace_path=[],
            sql=getattr(query, 'sql', ""),
            params=getattr(query, 'params', []),
            debug_sql=debug_sql,
            pretty_sql=debug_sql,
            database_kind=getattr(query, 'database_kind', None),
            parameter_log_policies=getattr(query, 'parameter_log_policies', None),
            sql_origin=getattr(query, 'sql_origin', None),
            started_at=started_at,
            ended_at=ended_at,
            elapsed=elapsed,
            result_count=result_count,
            result_type=None,
            affected_rows=affected_rows,
            result_summary=""
        )
        
        def set_summary():
            if result_count is not None:
                entry.result_summary = f"{result_count} rows returned"
                return
            if affected_rows is not None:
                entry.result_summary = f"{affected_rows} rows affected"

        set_summary()

        from .log_privacy import sql_log_projection
        entry = sql_log_projection(entry)
        logs = self.sql_logs()
        logs.append(entry)
        self._resources["sql_logs"] = logs
        self._write_diagnostic_sql_log(entry)
        
        buf = self.get_resource("UnifiedLogBuffer")
        if buf:
            buf.entries.append(UnifiedLogEntry(
                timestamp=started_at,
                user_identifier=self.user_identifier(),
                trace_chain=[],
                payload=LogPayload.Sql(entry)
            ))

    def _write_diagnostic_sql_log(self, entry: 'SqlLogEntry'):
        sink = self.get_resource("diagnostic_sql_log_sink")
        if sink is None:
            return
        try:
            sink.write(entry)
        except Exception:
            # An optional diagnostic destination must not change SQL outcomes.
            # Do not print the exception: custom sinks may include raw values.
            pass

    def register_executor(self, executor: Any):
        self.insert_resource("executor", executor)

    def set_event_sink(self, sink: Any):
        self._app_audit_sink = sink

    def with_event_sink(self, sink: Any) -> 'UserContext':
        self.set_event_sink(sink)
        return self

    # ==========================================
    # Context Attribute
    # ==========================================
    def put_attribute(self, key: str, value: Any):
        pass

    def get_attribute(self, key: str, clazz: Any = None) -> Optional[Any]:
        return None

    # ==========================================
    # Local Cache
    # ==========================================
    def put_to_local_cache(self, key: str, value: Any, time_to_live_in_seconds: Optional[int] = None):
        def put():
            expires_at = None
            if time_to_live_in_seconds is not None and time_to_live_in_seconds > 0:
                expires_at = time.monotonic() + time_to_live_in_seconds
            with _local_cache_lock:
                _local_cache[key] = (value, expires_at)

        self._observe_cache("local.put", "put", put, lambda _: {"teaql.cache.result": "stored"})

    def get_from_local_cache(self, key: str, clazz: Any = None) -> Optional[Any]:
        def get():
            with _local_cache_lock:
                entry = _local_cache.get(key)
                if entry is None:
                    return None
                value, expires_at = entry
                if expires_at is not None and time.monotonic() >= expires_at:
                    _local_cache.pop(key, None)
                    return None
                if clazz is not None and not isinstance(value, clazz):
                    return None
                return value

        def cache_result(value):
            if value is None:
                return 'miss'
            return 'hit'

        return self._observe_cache(
            "local.get", "get", get,
            lambda value: {"teaql.cache.result": cache_result(value)},
        )

    def remove_from_local_cache(self, key: str):
        def remove():
            with _local_cache_lock:
                _local_cache.pop(key, None)

        self._observe_cache(
            "local.remove", "remove", remove,
            lambda _: {"teaql.cache.result": "removed"},
        )

    # ==========================================
    # Remote Cache
    # ==========================================
    def put_to_remote_cache(self, key: str, value: Any, time_to_live_in_seconds: Optional[int] = None):
        def put():
            provider = self.get_resource("RemoteCacheProvider")
            if provider and hasattr(provider, 'put_to_remote_cache'):
                provider.put_to_remote_cache(key, value, time_to_live_in_seconds)

        self._observe_cache("remote.put", "put", put, lambda _: {"teaql.cache.result": "stored"})

    def get_from_remote_cache(self, key: str, clazz: Any = None) -> Optional[Any]:
        def get():
            provider = self.get_resource("RemoteCacheProvider")
            if provider and hasattr(provider, 'get_from_remote_cache'):
                return provider.get_from_remote_cache(key, clazz)
            return None

        def cache_result(value):
            if value is None:
                return 'miss'
            return 'hit'

        return self._observe_cache(
            "remote.get", "get", get,
            lambda value: {"teaql.cache.result": cache_result(value)},
        )

    def remove_from_remote_cache(self, key: str):
        def remove():
            provider = self.get_resource("RemoteCacheProvider")
            if provider and hasattr(provider, 'remove_from_remote_cache'):
                provider.remove_from_remote_cache(key)

        self._observe_cache(
            "remote.remove", "remove", remove,
            lambda _: {"teaql.cache.result": "removed"},
        )

    def _observe_cache(self, name: str, operation: str, work: Callable, completion: Callable):
        from .telemetry import RuntimeOperation, observe_runtime_operation_sync

        return observe_runtime_operation_sync(
            self.operation_telemetry(),
            RuntimeOperation("cache", name, {"teaql.cache.operation": operation}),
            work,
            completion,
        )

    # ==========================================
    # Local Lock
    # ==========================================
    def try_local_lock(self, key: str, timeout_millis: int, expire_millis: int) -> bool:
        owner = id(self)
        deadline = time.monotonic() + max(timeout_millis, 0) / 1000
        with _local_lock_condition:
            while True:
                now = time.monotonic()
                current = _local_locks.get(key)
                if current is None or (current[1] is not None and now >= current[1]):
                    expires_at = None
                    if expire_millis > 0:
                        expires_at = now + expire_millis / 1000
                    _local_locks[key] = (owner, expires_at)
                    return True
                if current[0] == owner:
                    expires_at = None
                    if expire_millis > 0:
                        expires_at = now + expire_millis / 1000
                    _local_locks[key] = (owner, expires_at)
                    return True
                remaining = deadline - now
                if remaining <= 0:
                    return False
                def resolve_lease_remaining():
                    if current[1] is not None:
                        return current[1] - now
                    return remaining

                lease_remaining = resolve_lease_remaining()
                _local_lock_condition.wait(min(remaining, max(lease_remaining, 0.001)))

    def unlock_local(self, key: str):
        owner = id(self)
        with _local_lock_condition:
            current = _local_locks.get(key)
            if current is not None and current[0] == owner:
                _local_locks.pop(key, None)
                _local_lock_condition.notify_all()

    # ==========================================
    # Remote Lock
    # ==========================================
    def try_remote_lock(self, key: str, timeout_millis: int, expire_millis: int) -> bool:
        provider = self.get_resource("RemoteLockProvider")
        if provider and hasattr(provider, 'try_remote_lock'):
            return provider.try_remote_lock(key, timeout_millis, expire_millis)
        return True

    def unlock_remote(self, key: str):
        provider = self.get_resource("RemoteLockProvider")
        if provider and hasattr(provider, 'unlock_remote'):
            provider.unlock_remote(key)


class TeaqlRuntime:
    def __init__(self, context: UserContext):
        self._ctx = context

    @property
    def context(self) -> UserContext:
        return self._ctx

    def get_service(self, name: str) -> Optional[Any]:
        return self._ctx.get_resource(name)

    def require_service(self, name: str) -> Any:
        return self._ctx.require_resource(name)

    def install(self, module: Any) -> 'TeaqlRuntime':
        self._ctx.install(module)
        return self

from enum import Enum, auto
from dataclasses import dataclass, field
from datetime import datetime, timedelta

class SqlLogOperation(Enum):
    Select = auto()
    Insert = auto()
    Update = auto()
    Delete = auto()
    Recover = auto()

    def is_select(self) -> bool:
        return self == SqlLogOperation.Select

    def is_mutation(self) -> bool:
        return not self.is_select()

@dataclass
class SqlLogOptions:
    select: bool = True
    mutation: bool = True

    @classmethod
    def disabled(cls) -> 'SqlLogOptions':
        return cls(False, False)

    @classmethod
    def select_only(cls) -> 'SqlLogOptions':
        return cls(True, False)

    @classmethod
    def mutation_only(cls) -> 'SqlLogOptions':
        return cls(False, True)

    @classmethod
    def all(cls) -> 'SqlLogOptions':
        return cls(True, True)

    def enabled_for(self, operation: SqlLogOperation) -> bool:
        if operation.is_select():
            return self.select
        return self.mutation

@dataclass
class SqlLogEntry:
    operation: SqlLogOperation
    comment: Optional[str]
    purpose: Optional[str]
    audit_reason: Optional[str]
    trace_path: List[Any]
    sql: str
    params: List[Any]
    debug_sql: str
    pretty_sql: str
    started_at: datetime
    ended_at: datetime
    elapsed: timedelta
    result_count: Optional[int]
    result_type: Optional[str]
    affected_rows: Optional[int]
    result_summary: str
    database_kind: Any = None
    parameter_log_policies: Optional[List[str]] = None
    sql_origin: Optional[str] = None
    masked_parameters: Optional[List[bool]] = None
    log_mode: Optional[str] = None
    omission_reason: Optional[str] = None
    execution_outcome: Optional[str] = None
    mutation_lineage: tuple[Any, ...] = ()
    trace_chain: tuple[Any, ...] = ()
    telemetry_correlation: Any = field(default=None, repr=False, compare=False)

class DiagnosticSqlLogSink:
    """Policy-projected SQL destination; the structured runtime sink is the default."""
    def write(self, entry: SqlLogEntry) -> None:
        raise NotImplementedError

class RuntimeDiagnosticSqlLogSink(DiagnosticSqlLogSink):
    def __init__(self, logger):
        self._logger = logger

    def write(self, entry: SqlLogEntry) -> None:
        from .log_privacy import sql_log_projection
        entry = sql_log_projection(entry)
        outcome = entry.execution_outcome or 'success'
        def resolve_level():
            if outcome in ('failure', 'error'):
                return 'ERROR'
            if outcome == 'retrying':
                return 'WARN'
            return 'INFO'

        level = resolve_level()
        identity = getattr(entry.telemetry_correlation, 'trace_id', None)
        def resolve_correlation_fields():
            if identity:
                return {'trace_id': identity}
            return {}

        correlation_fields = resolve_correlation_fields()
        def elapsed_ms():
            if entry.elapsed:
                return entry.elapsed.total_seconds() * 1000
            return 0

        self._logger.write(level, 'sql.' + entry.operation.name.lower(), 'TeaQL SQL execution',
            category='SQL', outcome=outcome, sql=entry.debug_sql,
            log_mode=entry.log_mode, omission_reason=entry.omission_reason,
            comment=entry.comment, purpose=entry.purpose, audit_reason=entry.audit_reason,
            duration_ms=elapsed_ms(),
            result_count=entry.result_count, affected_rows=entry.affected_rows,
            trace_chain=[str(node) for node in entry.trace_chain],
            trace_path=[str(node) for node in entry.trace_path], **correlation_fields)

class TextDiagnosticSqlLogSink(DiagnosticSqlLogSink):
    def __init__(self, writer=print):
        self._writer = writer

    def write(self, entry: SqlLogEntry) -> None:
        from .log_privacy import sql_log_projection
        entry = sql_log_projection(entry)
        elapsed_us = 0
        if entry.elapsed:
            elapsed_us = int(entry.elapsed.total_seconds() * 1000000)
        self._writer(
            f"[TeaQL SQL][{entry.operation.name.lower()}][{elapsed_us}us] "
            f"{entry.result_summary} outcome={entry.execution_outcome or 'unknown'} comment={entry.comment!r} purpose={entry.purpose!r} "
            f"auditReason={entry.audit_reason!r} tracePath={entry.trace_path!r} traceChain={entry.trace_chain!r}\n"
            f"SQL omission reason: {entry.omission_reason or 'none'}\n"
            f"Debug SQL: {entry.debug_sql}"
        )

@dataclass
class InfoLogEntry:
    message: str

class LogPayload:
    def __init__(self, data: Any):
        self._data = data

    @classmethod
    def Sql(cls, entry: SqlLogEntry) -> 'LogPayload':
        return cls(entry)

    @classmethod
    def Info(cls, entry: InfoLogEntry) -> 'LogPayload':
        return cls(entry)

@dataclass
class UnifiedLogEntry:
    timestamp: datetime
    user_identifier: Optional[str]
    trace_chain: List[Any]
    payload: LogPayload

class UnifiedLogBuffer:
    def __init__(self):
        self.entries: List[UnifiedLogEntry] = []

from abc import ABC, abstractmethod

class SchemaProvider(ABC):
    @abstractmethod
    async def _ensure_schema(self, context: 'UserContext', capability: object) -> None:
        pass

class DataStore(ABC):
    @abstractmethod
    async def get(self, key: str) -> Optional[Any]:
        pass
    
    @abstractmethod
    async def put(self, key: str, value: Any, timeout_seconds: Optional[int]) -> None:
        pass
        
    @abstractmethod
    async def remove(self, key: str) -> None:
        pass

class InMemoryDataStore(DataStore):
    def __init__(self):
        self.cache: Dict[str, Any] = {}

    async def get(self, key: str) -> Optional[Any]:
        if key in self.cache:
            val, expires_at = self.cache[key]
            if expires_at and datetime.now() > expires_at:
                del self.cache[key]
                return None
            return val
        return None

    async def put(self, key: str, value: Any, timeout_seconds: Optional[int]) -> None:
        expires_at = None
        if timeout_seconds:
            expires_at = datetime.now() + timedelta(seconds=timeout_seconds)
        self.cache[key] = (value, expires_at)

    async def remove(self, key: str) -> None:
        self.cache.pop(key, None)
