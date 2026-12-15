from teaql.runtime.logging import telemetry_for_context
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, AsyncIterator
from copy import deepcopy
from datetime import date, datetime, time as wall_time, timedelta, timezone
import asyncio
import hashlib
import logging
import time
import threading
from array import array
from dataclasses import fields, is_dataclass, replace
from enum import Enum
from uuid import uuid4
from teaql.data_service import (
    DataServiceExecutor, QueryExecutor, MutationExecutor,
    DataServiceCapabilities, QueryRequest, QueryResult,
    MutationRequest, MutationResult, ExecutionMetadata,
    DataServiceOperation, StreamChunk
)
from teaql.core.mutation import (
    InsertCommand, UpdateCommand, DeleteCommand, RecoverCommand, TraceNode
)
from .types import CompiledQuery, SqlCompileError
from .dialect import SqlDialect
from .scalar_normalization import normalize_loaded_booleans, validate_loaded_floating_point, validate_loaded_integrals
from teaql.core.expr import (
    AndExpr, BetweenExpr, BinaryExpr, BinaryOp, ExprFunction, FunctionExpr, IsNotNullExpr,
    IsNullExpr, NotExpr, OrExpr, SubQueryExpr, ColumnExpr, ValueExpr,
)
from teaql.core.query import Aggregate, AggregateFunction, SelectQuery
from teaql.core.request_tree import QueryOperation
from teaql.core.value import DataType, Timestamp, Value
from teaql.core.trace import canonical_sql_trace_path, physical_readback_path, trace_name
from teaql.runtime.telemetry import RuntimeOperation, observe_runtime_operation, start_runtime_operation
from teaql.runtime.query_list import observe_query_operation
from teaql.runtime.context import RetainedIdSet

_id_set_build_locks = {}
_id_set_build_locks_guard = threading.RLock()


class _RelationAssembly:
    """One derived load owns scalar keys; never attach them to result records."""
    def __init__(self, field):
        self.field = field
        self.keys = {}

    def capture(self, rows):
        self.keys = {id(row): row.get(self.field) for row in rows}

    def key(self, row):
        # Hydration mutates these same row dictionaries. Reordering (ID-set
        # paging) is fine, but a replacement must not silently drop membership.
        return self.keys[id(row)]


def _intent_bindings(compiled, request):
    # Resolve each source's policy before flattening: credential detection and
    # malformed-policy handling depend on the original statement, not the child.
    inherited = getattr(request, '_log_intent_source', None)
    def resolve_sources():
        if inherited is not None:
            return [inherited, compiled]
        return [compiled]

    sources = resolve_sources()
    result = CompiledQuery('', [], parameter_log_policies=[], sql_origin='generated')
    for source in sources:
        _append_intent_bindings(result, source)
    return result


def _append_intent_bindings(target, source):
    from teaql.runtime.log_privacy import _binding_policies
    target.params.extend(deepcopy(source.params))
    target.parameter_log_policies.extend(_binding_policies(source))
    operands = getattr(source, '_intent_operands', ())
    if operands:
        # This is a private provenance copy, not the executable statement. Apply
        # the same credential/unknown fail-closed policy before combining it.
        original = CompiledQuery('', [deepcopy(value) for value, _ in operands],
            parameter_log_policies=[policy for _, policy in operands], sql_origin='generated')
        target.params.extend(original.params)
        target.parameter_log_policies.extend(_binding_policies(original))


class _NoopContextManager:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

def _canonical_id_set_value(value):
    if isinstance(value, Value):
        return ("Value", str(value._type_hint), _canonical_id_set_value(value.val))
    if isinstance(value, Enum):
        return (type(value).__name__, value.name)
    if is_dataclass(value):
        return (type(value).__name__, tuple(
            (item.name, _canonical_id_set_value(getattr(value, item.name)))
            for item in fields(value)))
    if isinstance(value, dict):
        return tuple(sorted((str(key), _canonical_id_set_value(item)) for key, item in value.items()))
    if isinstance(value, (list, tuple)):
        return tuple(_canonical_id_set_value(item) for item in value)
    if isinstance(value, (str, int, float, bool, type(None))):
        return value
    return (type(value).__name__, str(value))

class SqlTransport(ABC):
    @abstractmethod
    async def fetch_all_sql(self, query: CompiledQuery) -> List[Dict[str, Any]]:
        pass
        
    @abstractmethod
    async def execute_sql(self, query: CompiledQuery) -> int:
        pass

    async def stream_sql(self, query: CompiledQuery, chunk_size: int) -> AsyncIterator[List[Dict[str, Any]]]:
        raise NotImplementedError("streaming query is not supported by this transport")

    async def verify_schema(self, entity) -> None:
        """Provider-specific storage guarantees that must fail before bootstrap."""

class SqlTransaction(ABC):
    @abstractmethod
    async def commit_sql(self) -> None:
        pass
        
    @abstractmethod
    async def rollback_sql(self) -> None:
        pass

class SqlTransactionTransport(SqlTransport):
    @abstractmethod
    async def begin_sql(self) -> 'SqlTransactionTransportTx':
        pass

class SqlTransactionTransportTx(SqlTransport, SqlTransaction):
    pass

class SqlExecutorError(Exception):
    pass

class CompileError(SqlExecutorError):
    def __init__(self, error: SqlCompileError):
        super().__init__(f"SQL compile error: {error}")
        self.error = error

class TransportError(SqlExecutorError):
    def __init__(self, error: Exception):
        super().__init__(f"Transport error: {error}")
        self.error = error

class SchemaProvider(ABC):
    @abstractmethod
    def get_entity(self, name: str) -> Optional[Any]:
        pass

class SimpleSchemaProvider(SchemaProvider):
    def __init__(self):
        self.entities = {}

    def get_entity(self, name: str):
        return self.entities.get(name)

    def register_entity(self, entity):
        self.entities[getattr(entity, '_name', '')] = entity


class SqlDataServiceExecutor(QueryExecutor, MutationExecutor):
    MAX_ID_ALLOCATION_ATTEMPTS = 100

    def __init__(self, dialect: SqlDialect, transport: SqlTransport, schema_provider: SchemaProvider):
        self.dialect = dialect
        self.transport = transport
        self.schema_provider = schema_provider
        # Context may legitimately have no ambient "db" resource. The actual
        # executor still needs a stable, non-recycled cache isolation identity.
        self._id_set_source_identity = uuid4().hex

    def _backend_name(self) -> str:
        kind = self.dialect.kind()
        name = getattr(kind, 'name', str(kind)).lower()
        if name == 'postgresql':
            return 'postgres'
        return name

    def _normalize_loaded_scalars(self, rows, descriptor, query=None):
        validate_loaded_integrals(rows, descriptor, query)
        validate_loaded_floating_point(rows, descriptor, query)
        normalize_loaded_booleans(rows, descriptor, query)
        self._normalize_loaded_dates(rows, descriptor, query)
        decimal_properties = {prop.name: prop for prop in descriptor.properties
                              if prop.property_type == DataType.Decimal
                              or str(prop.property_type).lower() in ("decimal", "numeric")}
        if not decimal_properties:
            return
        aliases = set()
        result_fields = {}
        if query is not None:
            aliases.update(aggregate.alias for aggregate in query.aggregates)
            aliases.update(projection.alias for projection in query.expr_projection)
            aliases.update(projection.property_name
                           for projection in query.raw_projections + query.dynamic_properties)
            for aggregate in query.aggregates:
                if (aggregate.function in (AggregateFunction.Sum, AggregateFunction.Min, AggregateFunction.Max)
                        and aggregate.field in decimal_properties):
                    result_fields[aggregate.alias] = aggregate.field
            for projection in query.expr_projection:
                expr = projection.expr
                def resolve_argument():
                    if isinstance(expr, FunctionExpr) and len(expr.args) == 1 and (expr.function in (ExprFunction.Sum, ExprFunction.Min, ExprFunction.Max)):
                        return expr.args[0]
                    if isinstance(expr, ColumnExpr):
                        return expr
                    return None

                argument = (resolve_argument())
                if isinstance(argument, ColumnExpr) and argument.name in decimal_properties:
                    result_fields[projection.alias] = argument.name
        for prop in decimal_properties.values():
            for key in {prop.name, prop.column_name_val} - aliases:
                result_fields[key] = prop.name
        for row in rows:
            for key, field in result_fields.items():
                if key in row and row[key] is not None:
                    try:
                        row[key] = self.dialect.normalize_decimal(row[key])
                    except ValueError:
                        raise ValueError(f"invalid loaded Decimal field {descriptor._name}.{field}") from None

    @staticmethod
    def _normalize_loaded_dates(rows, descriptor, query=None):
        """Declared Date/Time fields stay native through list, cursor and save readback.

        Do not guess from text content or convert computed aggregate aliases.
        Missing columns and loaded SQL NULL retain their distinct states.
        """
        properties = {prop.name: prop for prop in descriptor.properties
                      if prop.property_type in (DataType.Date, DataType.Time, DataType.Timestamp)
                      or str(prop.property_type).lower() in ('date', 'time', 'timestamp')}
        aliases = set()
        result_fields = {}
        if query is not None:
            aliases.update(aggregate.alias for aggregate in query.aggregates)
            aliases.update(projection.alias for projection in query.expr_projection)
            aliases.update(projection.property_name for projection in query.raw_projections + query.dynamic_properties)
            for aggregate in query.aggregates:
                if aggregate.function in (AggregateFunction.Min, AggregateFunction.Max) and aggregate.field in properties:
                    result_fields[aggregate.alias] = properties[aggregate.field]
            for projection in query.expr_projection:
                expr = projection.expr
                def resolve_argument():
                    if isinstance(expr, FunctionExpr) and len(expr.args) == 1 and (expr.function in (ExprFunction.Min, ExprFunction.Max)):
                        return expr.args[0]
                    if isinstance(expr, ColumnExpr):
                        return expr
                    return None

                argument = (resolve_argument())
                if isinstance(argument, ColumnExpr) and argument.name in properties:
                    result_fields[projection.alias] = properties[argument.name]
        for prop in properties.values():
            for key in {prop.name, prop.column_name_val} - aliases:
                result_fields[key] = prop
        for row in rows:
            for key, prop in result_fields.items():
                if key not in row or row[key] is None:
                    continue
                current = row[key]
                if prop.property_type == DataType.Timestamp or str(prop.property_type).lower() == 'timestamp':
                    try:
                        if isinstance(current, Timestamp):
                            current = current.millis
                        if isinstance(current, str):
                            def resolve_current():
                                if current.lstrip('-').isdigit():
                                    return int(current)
                                return datetime.fromisoformat(current.replace('Z', '+00:00'))

                            current = (resolve_current())
                        def convert_datetime():
                            if isinstance(current, datetime):
                                # Database DATETIME(3) is canonical UTC in the accepted
                                # MySQL mapping. Never consult the application host zone.
                                def with_timezone():
                                    if current.tzinfo is not None:
                                        return current
                                    return current.replace(tzinfo=timezone.utc)

                                row[key] = (with_timezone()).astimezone(timezone.utc)
                                return
                            if isinstance(current, int) and not isinstance(current, bool):
                                row[key] = datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(milliseconds=current)
                                return
                            raise ValueError()

                        convert_datetime()
                    except (TypeError, ValueError, OverflowError):
                        raise ValueError(f'invalid loaded Timestamp field {descriptor._name}.{prop.name}') from None
                    continue
                if prop.property_type == DataType.Time or str(prop.property_type).lower() == 'time':
                    def convert_text():
                        if isinstance(current, str):
                            try:
                                row[key] = wall_time.fromisoformat(current)
                            except ValueError:
                                raise ValueError(f'invalid loaded Time field {descriptor._name}.{prop.name}') from None
                            return
                        if not isinstance(current, wall_time):
                            raise ValueError(f'invalid loaded Time field {descriptor._name}.{prop.name}')

                    convert_text()
                    continue
                if isinstance(current, datetime):
                    row[key] = current.date()
                    continue
                if isinstance(current, str):
                    try:
                        row[key] = date.fromisoformat(current)
                    except ValueError:
                        raise ValueError(f'invalid loaded Date field {descriptor._name}.{prop.name}') from None
                    continue
                if not isinstance(current, date):
                    raise ValueError(f'invalid loaded Date field {descriptor._name}.{prop.name}')

    def _query_intent_bindings(self, compiled, request):
        """Capture declared descendant bindings before any physical parent log.

        Compile copies only for policy provenance: no SQL, list preparation,
        query-builder mutation or Context-owned redaction state.
        """
        source = _intent_bindings(compiled, request)
        pending = [(request.query, request.query.entity)]
        for original in getattr(request, '_log_intent_queries', ()):
            descriptor = self.schema_provider.get_entity(original.entity)
            if descriptor is None:
                continue
            candidate = deepcopy(original)
            self._resolve_subquery_entities(candidate.filter_expr)
            bindings = self.dialect.compile_select(descriptor, candidate)
            _append_intent_bindings(source, bindings)
            pending.append((original, original.entity))
        visited = set()
        while pending:
            query, entity = pending.pop()
            key = (id(query), entity)
            if key in visited:
                continue
            visited.add(key)
            descriptor = self.schema_provider.get_entity(entity)
            children = []
            for relation in query.relations:
                model = None
                if descriptor:
                    model = descriptor.relation_by_name(relation.name)
                if relation.query is not None and model is not None:
                    children.append((relation.query, model.target_entity))
            for aggregate in query.relation_aggregates:
                model = None
                if descriptor:
                    model = descriptor.relation_by_name(aggregate.relation_name)
                if model is not None:
                    children.append((aggregate.query, model.target_entity))
            for facet in query.facets:
                children.append((facet.query, facet.query.entity))
            for child, entity in children:
                if (id(child), entity) in visited:
                    continue
                child_descriptor = self.schema_provider.get_entity(entity)
                if child_descriptor is None:
                    continue  # execution still owns missing-schema diagnostics
                candidate = deepcopy(child)
                candidate.entity = entity
                self._resolve_subquery_entities(candidate.filter_expr)
                bindings = self.dialect.compile_select(child_descriptor, candidate)
                _append_intent_bindings(source, bindings)
                pending.append((child, entity))
        return source

    def _sync_generated_schema(self, context: 'UserContext') -> None:
        register = getattr(self.schema_provider, "register_entity", None)
        if callable(register) and context is not None:
            for entity in context.all_entities():
                register(entity)

    async def close(self) -> None:
        close = getattr(self.transport, "close", None)
        if callable(close):
            result = close()
            if hasattr(result, "__await__"):
                await result

    def _resolve_subquery_entities(self, expr) -> None:
        if expr is None:
            return
        if isinstance(expr, SubQueryExpr):
            if isinstance(expr.entity, str):
                descriptor = self.schema_provider.get_entity(expr.entity)
                if descriptor is None:
                    raise CompileError(SqlCompileError(
                        f"unknown subquery entity: {expr.entity}"))
                expr.entity = descriptor
            self._resolve_subquery_entities(getattr(expr.query, "filter_expr", None))
            return
        if isinstance(expr, (AndExpr, OrExpr)):
            for child in expr.exprs:
                self._resolve_subquery_entities(child)
            return
        if isinstance(expr, BinaryExpr):
            self._resolve_subquery_entities(expr.left)
            self._resolve_subquery_entities(expr.right)
            return
        if isinstance(expr, BetweenExpr):
            self._resolve_subquery_entities(expr.expr)
            self._resolve_subquery_entities(expr.lower)
            self._resolve_subquery_entities(expr.upper)
            return
        if isinstance(expr, (IsNullExpr, IsNotNullExpr, NotExpr)):
            self._resolve_subquery_entities(expr.expr)
            return
        if isinstance(expr, FunctionExpr):
            for child in expr.args:
                self._resolve_subquery_entities(child)

    def capabilities(self) -> DataServiceCapabilities:
        return DataServiceCapabilities(
            query=True,
            mutation=True,
            transaction=isinstance(self.transport, SqlTransactionTransport),
            schema=True,
            id_generation=True,
            batch_mutation=True,
            returning=False
        )

    def _record_statement(self, context, request, compiled, started_at, operation,
                          outcome, result_count=None, affected_rows=None, intent_privacy=None, correlation=None):
        """Project through context; never attach driver exceptions to diagnostics."""
        query = operation == DataServiceOperation.Query
        def resolve_entity():
            if query:
                return request.query.entity
            return request._data.entity

        entity = resolve_entity()
        def resolve_comment():
            if query:
                return request._comment
            return getattr(request, 'comment', None)

        comment = resolve_comment()
        if not query and callable(comment):
            comment = comment()
        provider = self._backend_name()
        sql_operation = 'select'
        if not (query):
            sql_operation = operation.name.lower()
        def trace_nodes():
            if query:
                return [TraceNode(kind='comment', name=request.origin_entity, comment=comment),
                                TraceNode(kind='purpose', name=request.origin_entity, comment=request._purpose),
                                *request.trace_chain]
            chain = [*request.mutation_lineage, *request.trace_chain()]
            root = next((trace_name(node) for node in chain if trace_name(node).strip()), entity)
            target_id = getattr(request._data, 'id', None)
            if target_id is None:
                target_id = getattr(request._data, 'values', {}).get('id')
            target_id = getattr(target_id, 'val', target_id)
            trace_source = [TraceNode(kind='auditReason', name=root, comment=comment),
                            *chain, TraceNode(kind='entity', name=entity, entity_id=target_id)]
            return trace_source

        trace_source = trace_nodes()
        def query_purpose():
            if query:
                return request._purpose
            return None

        def audit_reason():
            if query:
                return None
            return comment

        def query_chain():
            if query:
                return request.business_trace_chain
            return ()

        def mutation_chain():
            if query:
                return ()
            return request.mutation_lineage

        metadata = ExecutionMetadata(
            backend=provider, operation=operation, started_at=started_at,
            ended_at=datetime.now(), execution_outcome=outcome,
            parameterized_sql=compiled.sql, parameters=list(compiled.params),
            parameter_log_policies=compiled.parameter_log_policies,
            sql_origin=compiled.sql_origin, database_kind=self.dialect.kind(), debug_query='',
            result_count=result_count, affected_rows=affected_rows,
            comment=comment, purpose=query_purpose(),
            audit_reason=audit_reason(),
            trace_chain=canonical_sql_trace_path(trace_source, provider, sql_operation),
            request_trace_chain=query_chain(),
            mutation_lineage=mutation_chain(),
        )
        # Not a dataclass/wire field. This identity belongs to the physical call.
        metadata._sql_correlation = correlation
        if context is not None:
            try:
                source = None
                if query:
                    source = getattr(request, '_log_intent_source', None)
                target_id = None
                if not query:
                    target_id = getattr(request._data, 'id', None)
                    if target_id is None:
                        descriptor = self.schema_provider.get_entity(entity)
                        id_property = next((prop for prop in descriptor.properties
                            if getattr(prop, '_is_id', False) or getattr(prop, 'is_id_val', False)), None)
                        if id_property is not None:
                            target_id = getattr(request._data, 'values', {}).get(id_property.name)
                def record_metadata():
                    if source is None and target_id is None and intent_privacy is None:
                        context.record_metadata_log(metadata)
                        return
                    def target_ids():
                        if target_id is None:
                            return ()
                        return (target_id,)

                    context._record_metadata_log(metadata, intent_source=source,
                        intent_values=target_ids(),
                        intent_privacy=intent_privacy)

                record_metadata()
            except Exception:
                # A broken diagnostic destination must not replace an in-flight
                # driver failure, cancellation or generator close.
                if outcome == 'success':
                    raise
        return metadata

    def query_stream(self, context, request: QueryRequest, chunk_size: int):
        """Own the request at cursor creation; opening the driver stays lazy."""
        request.validate()
        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive")
        owned = request.with_query(request.query)
        return self._query_stream(context, owned, chunk_size)

    async def _query_stream(self, context, request: QueryRequest, chunk_size: int):
        if (request.query.relations or request.query.relation_aggregates or request.query.child_enhancements
                or request.query.object_group_bys or request.query.facets):
            raise ValueError(
                "streaming relation or aggregate enhancement is not supported; "
                "stream a root query or use execute_for_list"
            )
        entity_desc = self.schema_provider.get_entity(request.query.entity)
        if not entity_desc:
            raise CompileError(SqlCompileError(f"unknown entity: {request.query.entity}"))
        self._resolve_subquery_entities(request.query.filter_expr)
        compiled = self.dialect.compile_select(entity_desc, request.query)
        request._log_intent_source = self._query_intent_bindings(compiled, request)
        pending = None
        index = 0
        delivered = 0
        started_at = datetime.now()
        outcome = 'cancelled'
        from teaql.runtime.query_stream import stream_observation
        observation = stream_observation(context, self, request)
        telemetry = telemetry_for_context(context)
        statement = start_runtime_operation(telemetry, RuntimeOperation('provider', f'{self.dialect.kind()}.stream', {
            'teaql.provider.kind': str(self.dialect.kind()), 'teaql.provider.operation': 'query',
            'teaql.provider.execution': 'statement'}))
        if observation is not None:
            observation.bind_scope(statement)
        failure = None
        stream = None
        try:
            stream = self.transport.stream_sql(compiled, chunk_size)
            async for rows in stream:
                self._normalize_loaded_scalars(rows, entity_desc, request.query)
                if pending is not None:
                    delivered += len(pending)
                    statement.deactivate()
                    try:
                        yield StreamChunk(pending, index, False)
                    finally:
                        statement.activate()
                    index += 1
                pending = rows
            if pending is not None:
                delivered += len(pending)
                statement.deactivate()
                try:
                    yield StreamChunk(pending, index, True)
                finally:
                    statement.activate()
            outcome = 'success'
        except (asyncio.CancelledError, GeneratorExit):
            outcome = 'cancelled'
            raise
        except BaseException as error:
            outcome = 'failure'
            failure = error
            raise
        finally:
            try:
                close = getattr(stream, 'aclose', None)
                if close is not None:
                    await close()
            except BaseException as error:
                if outcome == 'success':
                    outcome = 'failure'
                    failure = error
                    raise
                # Preserve the error/close already being propagated.
            finally:
                def resolve_count():
                    if observation is not None:
                        return observation.delivered
                    return delivered

                count = resolve_count()
                def finish_statement():
                    if outcome == 'success':
                        statement.success({'teaql.result.cardinality': count})
                        return
                    if outcome == 'cancelled':
                        statement.cancelled({'teaql.result.cardinality': count})
                        return
                    statement.failure(failure)

                finish_statement()
                self._record_statement(context, request, compiled, started_at,
                                       DataServiceOperation.Query, outcome, result_count=count,
                                       correlation=statement.correlation)

    async def query(self, context: 'UserContext', request: QueryRequest) -> QueryResult:
        request.validate()
        return await observe_query_operation(
            context, self, request,
            lambda: self._query(context, request),
            lambda result: {"teaql.result.cardinality": len(result.rows)},
        )

    async def _query(self, context: 'UserContext', request: QueryRequest) -> QueryResult:
        request.validate()
        assembly = getattr(request, '_relation_assembly', None)
        request = request.with_query(request.query)
        self._sync_generated_schema(context)
        # Ownership is captured by QueryRequest, not supplied in wire data.
        # Internal relation/statistics/facet requests must not acquire the
        # outer result's default ceiling on re-entry to this executor.
        if request.parent_request is None:
            request.query.prepare_for_list()
        execution_query, retained_order, retained_empty = await self._prepare_id_set_page(context, request)
        if retained_empty:
            now = datetime.now()
            provider = self._backend_name()
            metadata = ExecutionMetadata(
                backend=provider, operation=DataServiceOperation.Query,
                started_at=now, ended_at=now, result_count=0,
                trace_chain=[],  # Logical empty result; no provider statement executed.
                comment=request._comment, purpose=request._purpose,
                request_trace_chain=request.business_trace_chain,
            )
            return QueryResult(rows=[], metadata=metadata)
        source = getattr(request, '_log_intent_source', None)
        request = request.with_query(execution_query)
        if source is not None:
            request._log_intent_source = source
        entity_desc = self.schema_provider.get_entity(request.query.entity)
        if not entity_desc and context:
            entities = context.get_resource("entities")
            if entities:
                for e in entities:
                    if getattr(e, "_name", None) == request.query.entity:
                        entity_desc = e
                        break
        if not entity_desc:
            raise CompileError(SqlCompileError(f"unknown entity: {request.query.entity}"))
        self._resolve_subquery_entities(request.query.filter_expr)
            
        try:
            compiled = self.dialect.compile_select(entity_desc, request.query)
        except SqlCompileError as e:
            raise CompileError(e)

        source = self._query_intent_bindings(compiled, request)
        request._log_intent_source = source
            
        start = datetime.now()
        try:
            telemetry = telemetry_for_context(context)
            statement = start_runtime_operation(telemetry, RuntimeOperation("provider", f"{self.dialect.kind()}.query", {
                    "teaql.provider.kind": str(self.dialect.kind()),
                    "teaql.provider.operation": "query",
                    "teaql.provider.execution": "statement",
                }))
            rows = await self.transport.fetch_all_sql(compiled)
            statement.success()
        except BaseException as e:
            if 'statement' in locals(): statement.failure(e)
            def failure_outcome():
                if isinstance(e, asyncio.CancelledError):
                    return 'cancelled'
                return 'failure'

            self._record_statement(context, request, compiled, start, DataServiceOperation.Query,
                                   failure_outcome(),
                                   correlation=getattr(locals().get('statement'), 'correlation', None))
            if isinstance(e, Exception):
                raise TransportError(e) from e
            raise
        metadata = self._record_statement(context, request, compiled, start,
                                          DataServiceOperation.Query, 'success', result_count=len(rows), correlation=statement.correlation)

        self._normalize_loaded_scalars(rows, entity_desc, request.query)

        if assembly is not None:
            assembly.capture(rows)
        # All local identities are captured before aggregate aliases or sibling
        # hydration can replace record fields.
        parent_keys = {relation.local_key: [row.get(relation.local_key) for row in rows]
                       for load in request.query.relations
                       if (relation := entity_desc.relation_by_name(load.name)) is not None}
        # Forward hydration may replace a scalar membership key with an object.
        # Compute related aggregates while those keys still identify their rows.
        await self._enhance_relation_aggregates(context, rows, request, source)
        await self._enhance_relations(context, rows, request, source, parent_keys)
        if retained_order:
            by_id = {int(row["id"]): row for row in rows if row.get("id") is not None}
            rows = [by_id[entity_id] for entity_id in retained_order if entity_id in by_id]

        facets = await self._query_facets(context, request, entity_desc)
        return QueryResult(rows=rows, metadata=metadata, facets=facets)

    async def _query_facets(self, context, request, entity_desc):
        """Count the current membership, then traverse each owned Facet selection."""
        from teaql.core.list import SmartList
        facets = {}
        for facet in getattr(request.query, 'facets', []):
            operation = request.derive_operation(request.query, facet.operation or QueryOperation(
                'facet', alias=facet.name, relation=facet.relation_name))
            relation = entity_desc.relation_by_name(facet.relation_name)
            # Legacy numeric partitions still work, but only model metadata can
            # identify a relationship or add a logical traversal to the trace.
            def resolve_member_field():
                if relation:
                    return relation.local_key
                return facet.relation_name

            member_field = resolve_member_field()
            target_field = 'id'
            if relation:
                target_field = relation.foreign_key
            if relation and relation.target_entity != facet.query.entity:
                raise CompileError(SqlCompileError(
                    f'facet target differs from relation: {request.query.entity}.{facet.relation_name}'))
            count_aliases = [aggregate.alias for aggregate in facet.query.aggregates
                             if aggregate.function == AggregateFunction.Count]
            sql_count_aliases = count_aliases or ['__teaql_facet_count']
            membership_query = deepcopy(request.query)
            membership_query.facets = []
            membership_query.relations = []
            membership_query.relation_aggregates = []
            membership_query.child_enhancements = []
            membership_query.object_group_bys = []
            membership_query.dynamic_properties = []
            membership_query.raw_projections = []
            membership_query.order_by_items = []
            membership_query.slice = None
            membership_query.partition_by = None
            membership_query.projection = []
            membership_query.expr_projection = []
            membership_query.aggregates = [Aggregate(AggregateFunction.Count, 'id', alias)
                                           for alias in sql_count_aliases]
            membership_query.group_by_items = [member_field]
            membership_result = await self._query(context, operation.derive_helper(
                membership_query, 'aggregate ' + facet.relation_name))
            member_property = entity_desc.property_by_name(member_field)
            def resolve_member_column():
                if member_property:
                    return member_property.column_name_val
                return member_field

            member_column = resolve_member_column()
            counts = {
                str(row[member_column]): int(row[sql_count_aliases[0]])
                for row in membership_result.rows
                if row.get(member_column) is not None
            }

            nested_query = deepcopy(facet.query)
            nested_query.aggregates = []
            nested_query.group_by_items = []
            for aggregate in nested_query.relation_aggregates:
                if aggregate.query.entity != request.query.entity:
                    continue
                # Reverse sums inherit complete source membership, not the
                # limited page or every row referencing this facet value.
                membership = deepcopy(request.query)
                membership.projection = ['id']
                membership.expr_projection = []
                membership.raw_projections = []
                membership.aggregates = []
                membership.group_by_items = []
                membership.relations = []
                membership.relation_aggregates = []
                membership.facets = []
                membership.child_enhancements = []
                membership.object_group_bys = []
                membership.dynamic_properties = []
                membership.order_by_items = []
                membership.slice = None
                membership.partition_by = None
                aggregate.query.and_filter(SubQueryExpr(ColumnExpr('id'), BinaryOp.In,
                                                         entity_desc, membership))
            if not facet.include_all_facets:
                # The target selection (and any Facets nested inside it) must
                # see only matching candidates before pagination/recursion.
                # Keep original key types and make empty membership explicit.
                member_values = [Value.from_any(row[member_column])
                                 for row in membership_result.rows
                                 if row.get(member_column) is not None]
                def resolve_membership():
                    if member_values:
                        return BinaryExpr(ColumnExpr(target_field), BinaryOp.In, ValueExpr(Value.List(member_values)))
                    return ValueExpr(Value.Bool(False))

                membership = (resolve_membership())
                nested_query.and_filter(membership)
            def facet_relation():
                if relation:
                    return facet.relation_name
                return None

            nested_request = operation.derive_child(nested_query, facet_relation())
            nested_result = await self._query(context, nested_request)
            facet_rows = []
            for row in nested_result.rows:
                count = counts.get(str(row.get(target_field)), 0)
                if not facet.include_all_facets and count == 0:
                    continue
                decorated = dict(row)
                for alias in count_aliases or ["count"]:
                    decorated[alias] = count
                facet_rows.append(decorated)
            facets[facet.name] = SmartList(facet_rows, facets=nested_result.facets)
        return facets

    async def _prepare_id_set_page(self, context, request: QueryRequest):
        query = request.query
        options = getattr(query, "id_set_pagination", None)
        if context is None or options is None:
            if context is not None:
                context.observe_id_set("ID_SET_DISABLED")
            return query, [], False
        if (query.slice is None or not query.slice.limit or query.partition_by is not None or
                query.aggregates or query.group_by_items or query.raw_sql is not None):
            context.observe_id_set("ID_SET_FALLBACK_UNSUPPORTED_SHAPE")
            return query, [], False
        if any(order.expr is not None or not order.field_name for order in query.order_by_items):
            context.observe_id_set("ID_SET_FALLBACK_NON_DETERMINISTIC_ORDER")
            return query, [], False

        stable = deepcopy(query)
        if not any(order.field_name == "id" for order in stable.order_by_items):
            stable.order_asc("id")
        query_key = self._id_set_query_key(context, stable, options.namespace)
        store = context.id_set_store()
        try:
            retained = store.get(query_key)
        except Exception:
            context.observe_id_set("ID_SET_FALLBACK_STORE_UNAVAILABLE")
            return query, [], False

        plan = "ID_SET_HIT"
        if retained is None:
            loop = asyncio.get_running_loop()
            lock_key = (id(loop), query_key)
            with _id_set_build_locks_guard:
                lock = _id_set_build_locks.setdefault(lock_key, asyncio.Lock())
            async with lock:
                try:
                    retained = store.get(query_key)
                except Exception:
                    context.observe_id_set("ID_SET_FALLBACK_STORE_UNAVAILABLE")
                    return query, [], False
                if retained is None:
                    id_query = deepcopy(stable)
                    id_query.projection = ["id"]
                    id_query.expr_projection = []
                    id_query.relations = []
                    id_query.relation_aggregates = []
                    id_query.child_enhancements = []
                    id_query.facets = []
                    id_query.slice = None
                    id_query.limit(options.max_ids + 1)
                    id_query.hard_limit_value = options.max_ids + 1
                    id_query.id_set_pagination = None
                    id_result = await self._query(context, request.derive_helper(
                        id_query, 'collect ' + query.entity + ' IDs for pagination'))
                    try:
                        ids = array("Q", (int(row["id"]) for row in id_result.rows))
                    except (KeyError, TypeError, ValueError, OverflowError):
                        context.observe_id_set("ID_SET_FALLBACK_UNSUPPORTED_SHAPE")
                        return query, [], False
                    if len(ids) > options.max_ids:
                        context.observe_id_set("ID_SET_FALLBACK_LIMIT_EXCEEDED", "LOWER_BOUND", len(ids))
                        return query, [], False
                    retained = RetainedIdSet(query_key, ids, time.time() + options.ttl_seconds)
                    try:
                        store.put(retained)
                    except Exception:
                        context.observe_id_set("ID_SET_FALLBACK_STORE_UNAVAILABLE")
                        return query, [], False
                    plan = "ID_SET_BUILD"
            with _id_set_build_locks_guard:
                if not lock.locked():
                    _id_set_build_locks.pop(lock_key, None)

        context.observe_id_set(plan, "EXACT", len(retained.ids))
        start = query.slice.offset
        if start >= len(retained.ids):
            return query, [], True
        end = min(start + query.slice.limit, len(retained.ids))
        page_ids = list(retained.ids[start:end])
        page = deepcopy(query)
        page.slice = None
        page.id_set_pagination = None
        page.and_filter(BinaryExpr(
            ColumnExpr("id"), BinaryOp.In,
            ValueExpr(Value.List([Value.from_any(entity_id) for entity_id in page_ids]))))
        return page, page_ids, False

    def _id_set_query_key(self, context, query: SelectQuery, namespace: str) -> str:
        normalized = deepcopy(query)
        normalized.slice = None
        normalized.projection = []
        normalized.expr_projection = []
        normalized.relations = []
        normalized.relation_aggregates = []
        normalized.comment_text = None
        normalized.trace_chain = []
        normalized.id_set_pagination = None
        scope = (namespace, self._id_set_source_identity, context.user_identifier(), id(context.get_resource("db")),
                 id(context.get_resource("request_policy")),
                 _canonical_id_set_value(context.get_resource("active_root")),
                 _canonical_id_set_value(normalized))
        return "teaql:id-set:v1:" + hashlib.sha256(repr(scope).encode("utf-8")).hexdigest()

    async def _enhance_relations(self, context, parents: List[Dict[str, Any]], request: QueryRequest,
                                 intent_source, parent_keys) -> None:
        query = request.query
        if not parents or not query.relations:
            return
        parent_desc = self.schema_provider.get_entity(query.entity)
        if parent_desc is None:
            raise CompileError(SqlCompileError(f"unknown entity: {query.entity}"))
        for load in query.relations:
            telemetry = telemetry_for_context(context)
            relation_scope = start_runtime_operation(telemetry, RuntimeOperation(
                "relation_load", f"{query.entity}.{load.name}", {
                    "teaql.entity.type": query.entity,
                    "teaql.relation.name": load.name,
                },
            ))
            try:
                relation = parent_desc.relation_by_name(load.name)
                if relation is None:
                    raise CompileError(SqlCompileError(f"missing relation: {query.entity}.{load.name}"))
                local_keys = parent_keys[relation.local_key]
                parent_ids = [key for key in local_keys if key is not None]
                def resolve_child_query():
                    if load.query is not None:
                        return deepcopy(load.query)
                    return SelectQuery(relation.target_entity)

                child_query = resolve_child_query()
                child_query.entity = relation.target_entity
                # A batched relation SELECT can serve several parents, but its
                # Facet counts belong to each parent's full filtered membership.
                # Preserve the finite selection tree while deferring that work
                # until scalar parent keys have been used to assemble the rows.
                def resolve_relation_facets():
                    if relation.is_many:
                        return child_query.facets
                    return []

                relation_facets = resolve_relation_facets()
                if relation_facets:
                    child_query.facets = []
                if relation.foreign_key not in child_query.projection:
                    child_query.projection.append(relation.foreign_key)
                limited = child_query.slice is not None and child_query.slice.limit is not None
                if limited:
                    # Aggregate rows have group identities, not source-row IDs.
                    def default_order():
                        if not child_query.aggregates:
                            return ['id']
                        return []

                    stable_fields = child_query.group_by_items or (
                        default_order())
                    for field in stable_fields:
                        if not any(order.field_name == field for order in child_query.order_by_items):
                            child_query.order_asc(field)
                threshold = child_query.top_n_probe_threshold_value
                provider_policy = self.dialect.relation_top_n_policy()
                use_probes = limited and (
                    provider_policy == "always_probe" and threshold is None
                    or threshold is not None and threshold > 0 and len(parent_ids) <= threshold
                )
                async def load_children():
                    if not parent_ids:
                        # Missing/NULL local keys have no relation membership.
                        # Do not compile IN [] or accidentally load orphan rows.
                        children, child_keys = [], []
                        selected_plan, probe_count = "empty", 0
                        return children, child_keys, selected_plan, probe_count
                    if use_probes:
                        children = []
                        child_keys = []
                        for parent_id in parent_ids:
                            probe = deepcopy(child_query)
                            probe.partition_by = None
                            probe.and_filter(BinaryExpr(
                                ColumnExpr(relation.foreign_key), BinaryOp.Eq,
                                ValueExpr(Value.from_any(parent_id))))
                            assembly = _RelationAssembly(relation.foreign_key)
                            loaded = (await self.query(context, request.derive(
                                probe, load.name, load.operation).with_log_intent(intent_source, assembly))).rows
                            children.extend(loaded)
                            child_keys.extend(assembly.key(row) for row in loaded)
                        selected_plan = "bounded_probes"
                        probe_count = len(parent_ids)
                        return children, child_keys, selected_plan, probe_count
                    values = Value.List([Value.from_any(value) for value in parent_ids])
                    child_query.and_filter(BinaryExpr(
                        ColumnExpr(relation.foreign_key), BinaryOp.In, ValueExpr(values)))
                    if limited:
                        child_query.partition_by_field(relation.foreign_key)
                    assembly = _RelationAssembly(relation.foreign_key)
                    children = (await self.query(context, request.derive(
                        child_query, load.name, load.operation).with_log_intent(intent_source, assembly))).rows
                    child_keys = [assembly.key(row) for row in children]
                    selected_plan = 'batch'
                    if limited:
                        selected_plan = 'window'
                    probe_count = 0
                    return children, child_keys, selected_plan, probe_count

                children, child_keys, selected_plan, probe_count = await load_children()
                for child in children:
                    child.pop("__teaql_partition_rank", None)
                buckets: Dict[Any, List[Dict[str, Any]]] = {}
                for key, child in zip(child_keys, children):
                    buckets.setdefault(key, []).append(child)
                for key, parent in zip(local_keys, parents):
                    related = buckets.get(key, [])
                    if relation_facets:
                        from teaql.core.list import SmartList
                        per_parent = deepcopy(child_query)
                        per_parent.facets = deepcopy(relation_facets)
                        per_parent.and_filter(BinaryExpr(
                            ColumnExpr(relation.foreign_key), BinaryOp.Eq,
                            ValueExpr(Value.from_any(key))))
                        facet_request = request.derive(per_parent, load.name, load.operation).with_log_intent(intent_source)
                        child_desc = self.schema_provider.get_entity(relation.target_entity)
                        related = SmartList(related, facets=await self._query_facets(
                            context, facet_request, child_desc))
                    # Preserve the provider's known FK even if target detail is
                    # filtered out. Unfetched properties are absent/NotLoaded.
                    def resolve_name():
                        if relation.is_many:
                            return related
                        if related:
                            return related[0]
                        if key is not None:
                            return {relation.foreign_key: key}
                        return None

                    parent[load.name] = resolve_name()
                def limit_value():
                    if limited:
                        return child_query.slice.limit
                    return 0

                def probe_threshold():
                    if threshold is not None:
                        return threshold
                    return -1

                relation_scope.success({
                    "teaql.result.cardinality": len(children),
                    "teaql.relation.parent_count": len(parent_ids),
                    "teaql.relation.per_parent_limit": (
                        limit_value()),
                    "teaql.relation.configured_probe_threshold": (
                        probe_threshold()),
                    "teaql.relation.selected_plan": selected_plan,
                    "teaql.relation.probe_count": probe_count,
                })
            except BaseException as error:
                relation_scope.failure(error)
                raise

    async def _enhance_relation_aggregates(self, context, parents: List[Dict[str, Any]], request: QueryRequest,
                                          intent_source=None) -> None:
        query = request.query
        if not parents or not query.relation_aggregates:
            return
        parent_desc = self.schema_provider.get_entity(query.entity)
        if parent_desc is None:
            raise CompileError(SqlCompileError(f"unknown entity: {query.entity}"))
        for aggregate in query.relation_aggregates:
            relation = parent_desc.relation_by_name(aggregate.relation_name)
            if relation is None:
                raise CompileError(SqlCompileError(
                    f"missing relation: {query.entity}.{aggregate.relation_name}"))
            parent_ids = [row[relation.local_key] for row in parents if relation.local_key in row]
            if not parent_ids:
                self._attach_empty_relation_aggregate(parents, aggregate, aggregate.query)
                continue
            child_query = deepcopy(aggregate.query)
            child_query.entity = relation.target_entity
            child_query.projection = []
            child_query.expr_projection = []
            child_query.order_by_items = []
            child_query.slice = None
            child_query.relations = []
            child_query.relation_aggregates = []
            if not child_query.aggregates:
                child_query.aggregates = [Aggregate(
                    AggregateFunction.Count, "id", aggregate.alias)]
            if relation.foreign_key not in child_query.group_by_items:
                child_query.group_by_items.append(relation.foreign_key)
            values = Value.List([Value.from_any(value) for value in parent_ids])
            child_query.and_filter(BinaryExpr(
                ColumnExpr(relation.foreign_key), BinaryOp.In, ValueExpr(values)))
            def aggregate_operation():
                if child_query.aggregates[0].function == AggregateFunction.Count:
                    return 'relation-count'
                return 'aggregate'

            operation = aggregate.operation or QueryOperation(
                aggregate_operation(),
                alias=aggregate.alias, relation=aggregate.relation_name)
            child_request = request.derive_aggregate(child_query, aggregate.relation_name, operation)
            rows = (await self.query(context, child_request.with_log_intent(intent_source))).rows
            child_desc = self.schema_provider.get_entity(relation.target_entity)
            foreign_property = None
            if child_desc:
                foreign_property = child_desc.property_by_name(relation.foreign_key)
            if foreign_property and foreign_property.column_name_val != relation.foreign_key:
                for row in rows:
                    if foreign_property.column_name_val in row:
                        row[relation.foreign_key] = row[foreign_property.column_name_val]
            buckets = {row[relation.foreign_key]: row for row in rows
                       if relation.foreign_key in row}
            for parent in parents:
                row = buckets.get(parent.get(relation.local_key))
                if row is None:
                    parent[aggregate.alias] = self._empty_aggregate_value(aggregate.query)
                    continue
                if aggregate.single_result:
                    def resolve_inner_alias():
                        if child_query.aggregates:
                            return child_query.aggregates[0].alias
                        return aggregate.alias

                    inner_alias = (resolve_inner_alias())
                    parent[aggregate.alias] = row.get(inner_alias)
                    continue
                parent[aggregate.alias] = {
                    key: value for key, value in row.items()
                    if key != relation.foreign_key
                }

    @staticmethod
    def _empty_aggregate_value(query: SelectQuery):
        if not query.aggregates or query.aggregates[0].function == AggregateFunction.Count:
            return 0
        return None

    def _attach_empty_relation_aggregate(self, parents, aggregate, query):
        def resolve_value():
            if aggregate.single_result:
                return self._empty_aggregate_value(query)
            return {}

        value = resolve_value()
        for parent in parents:
            parent[aggregate.alias] = value

    async def mutate(self, context: 'UserContext', request: MutationRequest) -> MutationResult:
        request.validate()
        if context is not None:
            context._require_mutation_invocation()
        self._sync_generated_schema(context)
        entity = getattr(request._data, "entity", "unknown")
        kind = type(request._data).__name__.replace("Command", "").lower()
        if context is not None:
            def check(data):
                if isinstance(data, MutationRequest):
                    check(data._data)
                    return
                if isinstance(data, list):
                    for child in data:
                        check(child)
                    return
                if not context.consume_mutation_checked(data):
                    context.check_and_fix_mutation(data)
            check(request._data)
        telemetry = telemetry_for_context(context)
        def resolve_scope():
            if context is not None:
                return context.mutation_policy_execution(request)
            return _NoopContextManager()

        scope = (
            resolve_scope()
        )
        with scope:
            from teaql.runtime.log_privacy import _MutationIntentPrivacy
            def descriptor(name):
                def entity_descriptor():
                    if context:
                        return context.entity(name)
                    return None

                return self.schema_provider.get_entity(name) or (entity_descriptor())
            privacy = _MutationIntentPrivacy.capture(request, descriptor)
            session = getattr(context, '_graph_session', None)
            if session is not None:
                privacy = session._intent_privacy.merge(privacy)
            return await observe_runtime_operation(
                telemetry,
                RuntimeOperation("mutation", f"{entity}.{kind}", {
                    "teaql.entity.type": entity,
                    "teaql.mutation.kind": kind,
                }),
                lambda: self._mutate(context, request, privacy),
            )

    async def _mutate(self, context: 'UserContext', request: MutationRequest, privacy=None) -> MutationResult:
        request.validate()
        if isinstance(self.transport, SqlTransactionTransport):
            transaction = await self.transport.begin_sql()
            executor = SqlDataServiceExecutor(self.dialect, transaction, self.schema_provider)
            from teaql.runtime.audit import _CommittedAuditJournal
            journal = None
            if context is not None:
                journal = _CommittedAuditJournal(context)
            try:
                def journal_context():
                    if journal:
                        return journal.context
                    return context

                result = await executor._mutate(journal_context(), request, privacy)
                await transaction.commit_sql()
            except BaseException:
                if journal:
                    journal.discard()
                # CancelledError is not an Exception. Release the transaction
                # on cancellation too, without replacing the original failure.
                try:
                    await transaction.rollback_sql()
                except BaseException:
                    pass
                raise
            if journal:
                await journal.committed()
            return result

        req_data = request._data
        if isinstance(req_data, list):
            start = datetime.now()
            results = []
            for child in req_data:
                def resolve_child_request():
                    if isinstance(child, MutationRequest):
                        return child.with_root_intent(request.intent)
                    return MutationRequest(child, comment=request.intent.comment)

                child_request = (resolve_child_request())
                lineage = child_request.mutation_lineage
                if (not isinstance(child_request._data, list) and lineage
                        and lineage[0].comment != request.intent.comment):
                    # A native batch has no aggregate entity/ID. Its reason
                    # prefixes each item's own responsibility type, without
                    # replacing the local chain or duplicating an existing root.
                    entity = lineage[0].entity_type or lineage[0].name or child_request._data.entity
                    child_request = child_request.with_mutation_lineage((TraceNode(
                        kind='auditReason', name=entity, entity_type=entity,
                        comment=request.intent.comment), *lineage))
                results.append(await self._mutate(context, child_request, privacy))
            affected = sum(result.affected_rows for result in results)
            return MutationResult(affected, {}, ExecutionMetadata(
                backend=self._backend_name(), operation=DataServiceOperation.Batch,
                started_at=start, ended_at=datetime.now(), affected_rows=affected,
                comment=request.intent.comment, audit_reason=request.intent.comment,
                statements=tuple(result.metadata for result in results)))
        entity_desc = self.schema_provider.get_entity(req_data.entity)
        if not entity_desc and context:
            entities = context.get_resource("entities")
            if entities:
                for e in entities:
                    if getattr(e, "_name", None) == req_data.entity:
                        entity_desc = e
                        break
        if not entity_desc:
            raise CompileError(SqlCompileError(f"unknown entity: {req_data.entity}"))

        id_prop = next(
            (
                p for p in getattr(entity_desc, 'properties', [])
                if getattr(p, '_is_id', False) or getattr(p, 'is_id_val', False)
            ),
            None,
        )
        if isinstance(req_data, InsertCommand) and id_prop is not None:
            allocator = None
            if context is not None:
                allocator = context.internal_id_allocator()
            def resolve_allocator():
                if allocator is not None:
                    return allocator
                return self

            allocator = resolve_allocator()
            async def assign_id():
                if id_prop.name not in req_data.values:
                    req_data.values[id_prop.name] = Value.from_any(
                        await allocator.next_id(req_data.entity)
                    )
                    return
                await allocator.ensure_id_floor(
                    req_data.entity, int(req_data.values[id_prop.name].val))

            await assign_id()
            version_prop = next((
                prop for prop in getattr(entity_desc, "properties", [])
                if getattr(prop, "_is_version", False)
            ), None)
            if version_prop is not None and version_prop.name not in req_data.values:
                req_data.values[version_prop.name] = Value.from_any(1)

        if not request.mutation_lineage:
            target_id = getattr(req_data, 'id', None)
            if target_id is None and id_prop is not None:
                target_id = getattr(req_data, 'values', {}).get(id_prop.name)
            request = request.with_mutation_lineage((TraceNode(
                kind='auditReason', name=req_data.entity, entity_type=req_data.entity,
                entity_id=getattr(target_id, 'val', target_id), comment=request.comment()),))
            
        try:
            def compile_statement():
                if isinstance(req_data, InsertCommand):
                    op = "insert"
                    compiled = self.dialect.compile_insert(entity_desc, req_data)
                    return op, compiled
                if isinstance(req_data, UpdateCommand):
                    op = "update"
                    compiled = self.dialect.compile_update(entity_desc, req_data)
                    return op, compiled
                if isinstance(req_data, DeleteCommand):
                    op = "delete"
                    compiled = self.dialect.compile_delete(entity_desc, req_data)
                    return op, compiled
                if isinstance(req_data, RecoverCommand):
                    op = "recover"
                    compiled = self.dialect.compile_recover(entity_desc, req_data)
                    return op, compiled
                raise CompileError(SqlCompileError(f"unsupported mutation type: {type(req_data)}"))

            op, compiled = compile_statement()
        except SqlCompileError as e:
            raise CompileError(e)

        start = datetime.now()
        last_insert_id = None
        operation = {'insert': DataServiceOperation.Insert, 'update': DataServiceOperation.Update,
                     'delete': DataServiceOperation.Delete, 'recover': DataServiceOperation.Recover}[op]
        try:
            telemetry = telemetry_for_context(context)
            statement = start_runtime_operation(telemetry, RuntimeOperation("provider", f"{self.dialect.kind()}.mutation", {
                    "teaql.provider.kind": str(self.dialect.kind()),
                    "teaql.provider.operation": op,
                    "teaql.provider.execution": "statement",
                }))
            affected_rows, last_insert_id = await self.transport.execute_sql(compiled)
            statement.success()
        except BaseException as e:
            if 'statement' in locals(): statement.failure(e)
            def failure_outcome():
                if isinstance(e, asyncio.CancelledError):
                    return 'cancelled'
                return 'failure'

            self._record_statement(context, request, compiled, start, operation,
                                   failure_outcome(),
                                   intent_privacy=privacy, correlation=getattr(locals().get('statement'), 'correlation', None))
            if isinstance(e, Exception):
                raise TransportError(e) from e
            raise
        metadata = self._record_statement(context, request, compiled, start, operation,
                                          'success', affected_rows=affected_rows, intent_privacy=privacy, correlation=statement.correlation)

        generated_values = {}
        if op == "insert":
            id_prop = next((
                p for p in getattr(entity_desc, 'properties', [])
                if getattr(p, '_is_id', False) or getattr(p, 'is_id_val', False)
            ), None)
            if id_prop:
                # TeaQL assigned the modeled identity before compiling INSERT.
                # SQLite lastrowid is a different key for BIGINT PRIMARY KEY;
                # it is only an identity fallback when no assigned key exists.
                assigned = req_data.values.get(id_prop.name)
                def record_id():
                    if assigned is not None:
                        generated_values[id_prop.name] = assigned
                        return
                    if last_insert_id:
                        generated_values[id_prop.name] = Value.val_u64(last_insert_id)

                record_id()

        id_prop = next(
            (
                p for p in getattr(entity_desc, 'properties', [])
                if getattr(p, '_is_id', False) or getattr(p, 'is_id_val', False)
            ),
            None,
        )
        persisted_record = None
        entity_id = None
        if id_prop:
            entity_id = generated_values.get(getattr(id_prop, 'name', 'id'))
        if entity_id is None:
            entity_id = getattr(req_data, 'id', None)
        if entity_id is None and id_prop is not None:
            entity_id = getattr(req_data, 'values', {}).get(id_prop.name)
        physically_deleted = isinstance(req_data, DeleteCommand) and not req_data.soft_delete
        if affected_rows > 0 and not physically_deleted and id_prop is not None and entity_id is not None:
            def projected_column(p):
                if p.column_name_val == p.name:
                    return self.dialect.quote_ident(p.column_name_val)
                return f'{self.dialect.quote_ident(p.column_name_val)} AS {self.dialect.quote_ident(p.name)}'

            columns = ", ".join(
                projected_column(p)
                for p in entity_desc.properties
            )
            table = self.dialect.quote_ident(entity_desc.table_name_val)
            id_column = self.dialect.quote_ident(id_prop.column_name_val)
            readback = CompiledQuery(
                f"SELECT {columns} FROM {table} WHERE {id_column} = {self.dialect.placeholder(1)}",
                [Value.from_any(entity_id)],
                parameter_log_policies=[self.dialect.field_log_policy(entity_desc, id_prop.name)],
                sql_origin='generated',
            )
            read_start = datetime.now()
            persisted_rows = None
            read_scope = start_runtime_operation(telemetry, RuntimeOperation('provider', f'{self.dialect.kind()}.readback', {
                'teaql.provider.kind': str(self.dialect.kind()), 'teaql.provider.operation': 'query', 'teaql.provider.execution': 'statement'}))
            try:
                persisted_rows = await self.transport.fetch_all_sql(readback)
                read_scope.success()
                if len(persisted_rows) != 1:
                    raise TransportError(RuntimeError(
                        f"expected one authoritative persisted row for {req_data.entity}, got {len(persisted_rows)}"))
                self._normalize_loaded_scalars(persisted_rows, entity_desc)
            except BaseException as error:
                read_scope.failure(error)
                self._record_readback(context, readback, compiled, metadata, read_start,
                                      persisted_rows, error, privacy, read_scope.correlation)
                raise
            persisted_record = persisted_rows[0]
            read_metadata = self._record_readback(context, readback, compiled, metadata,
                                                  read_start, persisted_rows, None, privacy, read_scope.correlation)
            metadata = replace(metadata, statements=(metadata, read_metadata))

        if affected_rows > 0 and context is not None:
            from teaql.runtime.audit import AuditFieldChange, MutationAuditKind, RawAuditEvent
            def audit_details():
                if isinstance(req_data, InsertCommand):
                    kind = MutationAuditKind.CREATED
                    entity_id = generated_values.get("id", req_data.values.get("id"))
                    changes = tuple(AuditFieldChange(name, None, value) for name, value in req_data.values.items())
                    return kind, entity_id, changes
                if isinstance(req_data, UpdateCommand):
                    kind = MutationAuditKind.UPDATED
                    entity_id = req_data.id
                    old_values = req_data.old_values or {}
                    changes = tuple(AuditFieldChange(name, old_values.get(name), value) for name, value in req_data.values.items())
                    return kind, entity_id, changes
                if isinstance(req_data, DeleteCommand):
                    kind = MutationAuditKind.DELETED
                    entity_id = req_data.id
                    changes = ()
                    return kind, entity_id, changes
                kind = MutationAuditKind.RECOVERED
                entity_id = req_data.id
                changes = ()
                return kind, entity_id, changes

            kind, entity_id, changes = audit_details()
            await context.send_audit_event(RawAuditEvent(
                kind,
                req_data.entity,
                entity_id,
                changes,
                request.mutation_lineage,
                context.user_identifier(),
                context.get_resource("bootstrapCategory"),
                context.current_mutation_governance(),
                _intent_privacy=privacy,
            ))
        return MutationResult(
            affected_rows=affected_rows,
            generated_values=generated_values,
            metadata=metadata,
            persisted_record=persisted_record,
        )

    def _record_readback(self, context, readback, source, write_metadata, started_at, rows, error, privacy=None, correlation=None):
        # A driver returning zero/multiple rows succeeded as SQL; validation of
        # the authoritative snapshot is a separate business failure.
        def resolve_outcome():
            if rows is not None:
                return 'success'
            if isinstance(error, asyncio.CancelledError):
                return 'cancelled'
            return 'failure'

        outcome = (resolve_outcome())
        def row_count():
            if rows is not None:
                return len(rows)
            return None

        metadata = replace(write_metadata, operation=DataServiceOperation.Query,
            purpose='verify the persisted mutation result',
            started_at=started_at, ended_at=datetime.now(), execution_outcome=outcome,
            parameterized_sql=readback.sql, parameters=list(readback.params),
            parameter_log_policies=readback.parameter_log_policies, sql_origin=readback.sql_origin,
            affected_rows=None, result_count=row_count(),
            trace_chain=physical_readback_path(write_metadata.trace_chain))
        metadata._sql_correlation = correlation
        if context is None:
            return metadata
        try:
            context._record_metadata_log(metadata, intent_source=source,
                intent_values=tuple(readback.params[:1]), intent_privacy=privacy)
        except BaseException:
            # An in-flight readback error must survive a diagnostic sink failure.
            pass
        return metadata

    async def next_id(self, entity: str) -> int:
        await self.transport.execute_sql(CompiledQuery(
            "CREATE TABLE IF NOT EXISTS teaql_id_space ("
            "type_name VARCHAR(255) NOT NULL PRIMARY KEY, "
            "current_level BIGINT NOT NULL)", []))
        first = self.dialect.placeholder(1)
        second = self.dialect.placeholder(2)
        third = self.dialect.placeholder(3)
        for attempt in range(1, self.MAX_ID_ALLOCATION_ATTEMPTS + 1):
            rows = await self.transport.fetch_all_sql(CompiledQuery(
                f"SELECT current_level FROM teaql_id_space WHERE type_name = {first}",
                [Value.from_any(entity)]))
            if not rows:
                try:
                    changed, _ = await self.transport.execute_sql(CompiledQuery(
                        f"INSERT INTO teaql_id_space(type_name, current_level) "
                        f"VALUES ({first}, 1)", [Value.from_any(entity)]))
                    if changed == 1:
                        return 1
                    raise RuntimeError(
                        f"ID space insert for {entity} changed {changed} rows")
                except Exception:
                    winner = await self.transport.fetch_all_sql(CompiledQuery(
                        f"SELECT current_level FROM teaql_id_space WHERE type_name = {first}",
                        [Value.from_any(entity)]))
                    if not winner:
                        raise
                    continue
            current = int(rows[0]["current_level"])
            if current >= 2**63 - 1:
                raise RuntimeError(f"ID space overflow for {entity}")
            next_value = current + 1
            changed, _ = await self.transport.execute_sql(CompiledQuery(
                "UPDATE teaql_id_space SET current_level = " + first
                + " WHERE type_name = " + second + " AND current_level = " + third,
                [Value.from_any(next_value), Value.from_any(entity), Value.from_any(current)]))
            if changed == 1:
                return next_value
            if changed != 0:
                raise RuntimeError(
                    f"ID space update for {entity} changed {changed} rows on attempt {attempt}")
        raise RuntimeError(
            f"Unable to allocate ID for {entity} after "
            f"{self.MAX_ID_ALLOCATION_ATTEMPTS} optimistic-lock attempts")

    async def ensure_id_floor(self, entity: str, floor: int) -> None:
        if floor < 0 or floor >= 2**63:
            raise ValueError(f"Invalid ID space floor {floor} for {entity}")
        await self.transport.execute_sql(CompiledQuery(
            "CREATE TABLE IF NOT EXISTS teaql_id_space ("
            "type_name VARCHAR(255) NOT NULL PRIMARY KEY, "
            "current_level BIGINT NOT NULL)", []))
        placeholders = [self.dialect.placeholder(index) for index in (1, 2, 3)]
        for attempt in range(1, self.MAX_ID_ALLOCATION_ATTEMPTS + 1):
            rows = await self.transport.fetch_all_sql(CompiledQuery(
                f"SELECT current_level FROM teaql_id_space WHERE type_name = {placeholders[0]}",
                [Value.from_any(entity)]))
            if not rows:
                try:
                    changed, _ = await self.transport.execute_sql(CompiledQuery(
                        "INSERT INTO teaql_id_space(type_name, current_level) VALUES ("
                        f"{placeholders[0]}, {placeholders[1]})",
                        [Value.from_any(entity), Value.from_any(floor)]))
                    if changed == 1:
                        return
                except Exception:
                    winner = await self.transport.fetch_all_sql(CompiledQuery(
                        f"SELECT current_level FROM teaql_id_space WHERE type_name = {placeholders[0]}",
                        [Value.from_any(entity)]))
                    if not winner:
                        raise
                continue
            current = int(rows[0]["current_level"])
            if current >= floor:
                return
            changed, _ = await self.transport.execute_sql(CompiledQuery(
                f"UPDATE teaql_id_space SET current_level = {placeholders[0]} "
                f"WHERE type_name = {placeholders[1]} AND current_level = {placeholders[2]}",
                [Value.from_any(floor), Value.from_any(entity), Value.from_any(current)]))
            if changed == 1:
                return
            if changed != 0:
                raise RuntimeError(
                    f"ID space floor update for {entity} changed {changed} rows "
                    f"on attempt {attempt}")
        raise RuntimeError(
            f"Unable to synchronize ID space floor for {entity} after "
            f"{self.MAX_ID_ALLOCATION_ATTEMPTS} optimistic-lock attempts")

    async def _ensure_schema(self, context: 'UserContext', capability: object) -> None:
        from teaql.runtime._schema_capability import SCHEMA_CAPABILITY
        if capability is not SCHEMA_CAPABILITY:
            raise PermissionError("Ensure Schema is available only through UserContext.ensure_schema()")
        self._sync_generated_schema(context)
        enable_soundex = getattr(self.transport, "enable_soundex", None)
        if callable(enable_soundex):
            await enable_soundex()
        entities = context.all_entities()
        if not entities:
            entities = context.get_resource("entities") or []
        for entity in entities:
            try:
                # Create table
                create_sql = self.dialect.compile_create_table(entity)
                await self.transport.execute_sql(CompiledQuery(create_sql, []))
                
                # Add columns if needed
                # For simplicity in this naive python port, we'll try to add all columns and ignore errors
                for prop in getattr(entity, 'properties', []):
                    try:
                        add_sql = self.dialect.compile_add_column(entity, prop)
                        await self.transport.execute_sql(CompiledQuery(add_sql, []))
                    except Exception:
                        pass
                        
                # Create indexes
                try:
                    indexes = self.dialect.schema_indexes_sqls(entity)
                    for idx_sql in indexes:
                        await self.transport.execute_sql(CompiledQuery(idx_sql, []))
                except Exception:
                    pass
            except Exception as error:
                # Preserve the existing best-effort schema behavior, but never
                # forward driver exception text to an uncontrolled log sink.
                logging.getLogger("teaql.sql").warning(
                    "Schema creation failed for entity %s (%s)",
                    getattr(entity, '_name', type(entity).__name__),
                    type(error).__name__,
                )
            verify_schema = getattr(self.transport, "verify_schema", None)
            if callable(verify_schema):
                await verify_schema(entity)
        await self.transport.execute_sql(CompiledQuery(
            "CREATE TABLE IF NOT EXISTS teaql_id_space ("
            "type_name VARCHAR(255) NOT NULL PRIMARY KEY, "
            "current_level BIGINT NOT NULL)", []))
        await self.transport.execute_sql(CompiledQuery(
            "CREATE TABLE IF NOT EXISTS teaql_business_id_space ("
            "scope_key VARCHAR(512) NOT NULL PRIMARY KEY, "
            "current_value BIGINT NOT NULL, "
            "version BIGINT NOT NULL, "
            "updated_at BIGINT NOT NULL)", []))

    async def begin(self, context: 'UserContext') -> 'teaql.data_service.Transaction':
        if not isinstance(self.transport, SqlTransactionTransport):
            raise Exception("Transport does not support transactions")
        tx = await self.transport.begin_sql()
        return SqlDataServiceTransaction(self.dialect, tx, self.schema_provider)

    def _require_business_operations(self):
        from teaql.runtime.business_operation import BusinessOperationError
        path = getattr(self.transport, 'db_path', '')
        if (not getattr(self.transport, 'serializes_business_operations', False)
                or not path or path == ':memory:' or 'mode=memory' in path or path.startswith('file::memory:')):
            raise BusinessOperationError('OPERATION_UNSUPPORTED',
                                         'business operations require a qualified file-SQLite provider')

    async def ensure_business_operation_schema(self):
        """Explicit startup step, never implicit DDL in a business operation."""
        from .business_operation import SCHEMAS
        self._require_business_operations()
        for statement in SCHEMAS:
            await self.transport.execute_sql(CompiledQuery(statement, []))

    async def begin_business_operation(self, context):
        self._require_business_operations()
        return await self.begin(context)

class SqlDataServiceTransaction(QueryExecutor, MutationExecutor):
    def __init__(self, dialect: SqlDialect, transport: SqlTransactionTransportTx, schema_provider: SchemaProvider):
        self.dialect = dialect
        self.transport = transport
        self.schema_provider = schema_provider
        self._audit_journal = None
        self._audit_owner = None
        self._completed = False

    def capabilities(self) -> DataServiceCapabilities:
        return DataServiceCapabilities(
            query=True,
            mutation=True,
            transaction=False,
            schema=True,
            id_generation=True,
            batch_mutation=True,
            returning=False
        )

    async def query(self, context: 'UserContext', request: QueryRequest) -> QueryResult:
        executor = SqlDataServiceExecutor(self.dialect, self.transport, self.schema_provider)
        return await executor.query(context, request)

    async def mutate(self, context: 'UserContext', request: MutationRequest) -> MutationResult:
        request.validate()
        if self._completed:
            raise RuntimeError('SQL transaction is already completed')
        if context is not None:
            context._require_mutation_invocation()
            if context._graph_session is None:
                def deliver_audit():
                    if self._audit_journal is None:
                        from teaql.runtime.audit import _CommittedAuditJournal
                        self._audit_journal = _CommittedAuditJournal(context)
                        self._audit_owner = context
                        self._audit_journal.context._mutation_policy = context._mutation_policy.for_invocation()
                        self._audit_journal.context._checked_mutations = set()
                        return
                    if self._audit_owner is not context:
                        raise RuntimeError('SQL transaction audit owner cannot change')

                deliver_audit()
                context = self._audit_journal.context
        executor = SqlDataServiceExecutor(self.dialect, self.transport, self.schema_provider)
        return await executor.mutate(context, request)

    async def next_id(self, entity: str) -> int:
        executor = SqlDataServiceExecutor(self.dialect, self.transport, self.schema_provider)
        return await executor.next_id(entity)

    async def lookup_business_result(self, scope, operation, key):
        from .business_operation import lookup
        return await lookup(self.transport, scope, operation, key)

    async def store_business_result(self, scope, operation, key, fingerprint, result, actor):
        from .business_operation import store
        await store(self.transport, scope, operation, key, fingerprint, result, actor)

    async def ensure_id_floor(self, entity: str, floor: int) -> None:
        executor = SqlDataServiceExecutor(self.dialect, self.transport, self.schema_provider)
        await executor.ensure_id_floor(entity, floor)

    async def commit(self, context: 'UserContext') -> None:
        from teaql.runtime.graph_session import GraphCommittedError
        if self._completed:
            raise RuntimeError('SQL transaction is already completed')
        failures = []
        try:
            await self.transport.commit_sql()
        except GraphCommittedError as error:
            failures.extend(error.failures)
        self._completed = True
        if self._audit_journal:
            try:
                await self._audit_journal.committed()
            except GraphCommittedError as error:
                failures.extend(error.failures)
        if failures:
            raise GraphCommittedError(failures)

    async def rollback(self, context: 'UserContext') -> None:
        if self._audit_journal:
            self._audit_journal.discard()
        self._completed = True
        await self.transport.rollback_sql()
