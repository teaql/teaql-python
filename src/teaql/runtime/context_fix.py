"""Model-owned Context assignments in a synchronous, invocation-local frame."""
from contextlib import contextmanager
from contextvars import ContextVar
from collections.abc import MutableMapping
from copy import deepcopy
from dataclasses import dataclass
from datetime import date, datetime, time
from decimal import Decimal
from inspect import isawaitable, iscoroutine
from math import isfinite
from secrets import token_hex
import json

from teaql.core.value import Timestamp, Value
from .i18n import CheckException, CheckResult, ObjectLocation
from .loaded_scalar_snapshot import LoadedScalarSnapshots

_active = ContextVar("teaql_context_fix_frame", default=None)
_UNSET = object()


@dataclass(frozen=True)
class ContextFixInput:
    entity: str
    field: str
    function: str
    arguments: tuple[str, ...]
    operation: str
    now: datetime


def _fields(context, entity):
    descriptor = context.entity(entity)
    return {prop.name: (getattr(prop, "create_function", None),
                        getattr(prop, "update_function", None), prop.property_type)
            for prop in getattr(descriptor, "properties", ())
            if getattr(prop, "create_function", None) or getattr(prop, "update_function", None)}


class ContextFix:
    @staticmethod
    @contextmanager
    def scope(context, entity, record, location=None, *, operation=None, old_values=None):
        """Internal Checker boundary; caller JSON cannot create this capability."""
        if not isinstance(record, MutableMapping):
            yield
            return
        previous = _active.get()
        if previous and previous["context"] is context and previous["record"] is record:
            yield
            return
        fields = _fields(context, entity)
        operation = operation or context.get_resource("fix_operation")
        old = old_values or {}
        def has_business_change():
            return operation == "insert" or (operation == "update" and any(
                isinstance(name, str) and name not in fields and name not in ("id", "version") and not name.startswith("_")
                and (name not in old or not LoadedScalarSnapshots.same_value(value, old[name]))
                for name, value in record.items()))
        eligible = has_business_change()
        before = {name: deepcopy(record[name]) for name in fields if name in record}
        frame = dict(context=context, entity=entity, record=record, location=location or ObjectLocation(),
                     fields=fields, operation=operation, eligible=eligible, now=_UNSET)
        token = _active.set(frame)
        try:
            try:
                yield
            except BaseException:
                for name in fields:
                    if name in before:
                        record[name] = deepcopy(before[name])
                        continue
                    record.pop(name, None)
                raise
            # Fix may repair the final business edit back to its baseline.
            # Keep business repairs; do not let copied Context values persist
            # as the sole remaining change, and do not execute Fix again.
            if operation == "update" and not has_business_change():
                for name in fields:
                    if name in before:
                        record[name] = deepcopy(before[name])
                        continue
                    record.pop(name, None)
        finally:
            _active.reset(token)

    @staticmethod
    def allowed(context, record):
        frame = _active.get()
        return bool(frame and frame["context"] is context and frame["record"] is record and frame["eligible"])

    @staticmethod
    def apply(context, record, field, function, arguments=(), *, location_name=None):
        frame = _active.get()
        def resolve_prefix():
            if frame and frame['context'] is context and (frame['record'] is record):
                return frame['location']
            return ObjectLocation()

        prefix = resolve_prefix()
        location = prefix.property(location_name or field)
        entity = None
        if frame:
            entity = frame['entity']
        def invalid():
            result = CheckResult("invalid_type", location, entity_type=entity,
                                message=f"Context Fix failed at {entity}.{location.model_path}")
            context.translate_check_results([result])
            return CheckException([result])
        if not frame or frame["context"] is not context or frame["record"] is not record:
            raise invalid()
        if not frame["eligible"]:
            return
        declaration = frame["fields"].get(field)
        index = 1
        if frame['operation'] == 'insert':
            index = 0
        if not declaration or not declaration[index] or declaration[index] != function:
            raise invalid()
        failure = None
        try:
            if frame["now"] is _UNSET:
                frame["now"] = deepcopy(context.get_resource("fix_time"))
            now = deepcopy(frame["now"])
            resolver = context.get_resource("context_fix_resolver")
            def resolve_value():
                if resolver is not None:
                    return resolver(context, ContextFixInput(entity, field, function, tuple(arguments), frame["operation"], now))
                if function == "now":
                    return now
                if function == "uniStr":
                    def prefix():
                        if arguments:
                            return arguments[0]
                        return ''

                    return (prefix()) + token_hex(16)
                raise ValueError("Context function requires a configured resolver")

            value = resolve_value()
            if isawaitable(value):
                def discard_awaitable():
                    if iscoroutine(value):
                        value.close()
                        return
                    if callable(getattr(value, "add_done_callback", None)):
                        def consume_exception(future):
                            if future.cancelled():
                                return None
                            return future.exception()

                        value.add_done_callback(consume_exception)

                discard_awaitable()
                raise TypeError("prepare asynchronous Context inputs before save")
            def resolve_raw():
                if isinstance(value, Value):
                    return value.val
                return value

            raw = resolve_raw()
            if not ContextFix._valid(declaration[2], raw):
                raise TypeError("invalid Context field type")
            kind = getattr(declaration[2], "name", declaration[2])
            def field_value():
                if kind == 'Json':
                    return Value.Json(raw)
                return Value.from_any(value)

            record[field] = deepcopy(field_value())
            def origin_kind():
                if function == 'now':
                    return 'clock'
                return 'context'

            def source_name():
                if function == 'now':
                    return 'graphClock'
                return 'contextFunction:' + function

            context.record_fix_evidence(entity, location_name or field,
                origin_kind(),
                source_name())
        except Exception:
            # Leave the raw exception's catch scope before raising. No cause or
            # hidden __context__ containing provider credentials is retained.
            failure = invalid()
        if failure is not None:
            raise failure from None

    @staticmethod
    def _valid(kind, value):
        if value is None:
            return True  # Required remains a generated model check.
        kind = getattr(kind, "name", kind)
        if kind in ("String", "Text", "LargeText"):
            return isinstance(value, str)
        if kind == "Bool":
            return type(value) is bool
        if kind in ("I64", "U64"):
            def within_range():
                if kind == 'U64':
                    return 0 <= value < 1 << 64
                return -(1 << 63) <= value < 1 << 63

            return type(value) is int and (within_range())
        if kind == "F64":
            return type(value) is float and isfinite(value)
        if kind == "Decimal":
            return isinstance(value, Decimal) and value.is_finite()
        if kind == "Timestamp":
            return isinstance(value, datetime) or (isinstance(value, Timestamp) and type(value.millis) is int
                                                    and -(1 << 63) <= value.millis < 1 << 63)
        if kind == "Date":
            return isinstance(value, date) and not isinstance(value, datetime)
        if kind == "Time":
            return isinstance(value, time)
        if kind == "Json":
            json.dumps(value, allow_nan=False)
            return True
        return False

    @staticmethod
    def capture_graph(context, entity):
        """Internal: undo follows this graph entity's actual rekeyed identity."""
        fields = _fields(context, entity._teaql_entity_key().entity)
        session = context._graph_session
        if fields and session is not None:
            undo = entity._entity_root._capture_fields(entity._teaql_entity_key(), fields, entity._teaql_entity_key)
            session.after_rollback(undo)
