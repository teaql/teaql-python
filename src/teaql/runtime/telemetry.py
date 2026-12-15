from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Dict, Generic, Optional, Protocol, TypeVar


AttributeValue = str | int | float | bool
T = TypeVar("T")

FORBIDDEN_ATTRIBUTES = frozenset({
    "teaql.entity.id",
    "teaql.user.id",
    "teaql.tenant.id",
    "teaql.query.parameters",
    "teaql.field.values",
    "teaql.audit.reason",
    "db.query.parameter_values",
    "http.request.body",
    "url.full",
})


def runtime_error_category(error_or_type: BaseException | str) -> str:
    """Derive a stable category from a native error type, never its message."""
    def category_name():
        if isinstance(error_or_type, str):
            return error_or_type
        return type(error_or_type).__name__

    error_type = category_name().lower()
    rules = (
        ("timeout", ("timeout", "deadline")),
        ("authorization", ("authentication", "authorization", "unauthorized", "forbidden", "permission")),
        ("validation", ("validation", "invalidargument", "valueerror", "parse", "format")),
        ("conflict", ("conflict", "optimistic", "version", "duplicate", "alreadyexists")),
        ("transport", ("transport", "network", "connection", "socket", "http", "ioerror")),
        ("provider", ("provider", "sql", "database", "jdbc")),
    )
    return next((category for category, terms in rules
                 if any(term in error_type for term in terms)), "internal")


@dataclass(frozen=True)
class RuntimeOperation:
    family: str
    name: str
    attributes: Dict[str, AttributeValue] = field(default_factory=dict)

    def safe(self) -> "RuntimeOperation":
        attributes: Dict[str, AttributeValue] = {
            "teaql.operation.family": self.family,
            "teaql.operation.name": self.name,
        }
        attributes.update({
            key: value for key, value in self.attributes.items()
            if key not in FORBIDDEN_ATTRIBUTES
            and isinstance(value, (str, int, float, bool))
        })
        return RuntimeOperation(self.family, self.name, attributes)


class RuntimeTelemetryScope(Protocol):
    def success(self, attributes: Optional[Dict[str, AttributeValue]] = None) -> None: ...
    def failure(self, error: BaseException) -> None: ...


class RuntimeTelemetry(Protocol):
    def start(self, operation: RuntimeOperation) -> RuntimeTelemetryScope: ...
    def inject(self, carrier: Dict[str, str]) -> None: ...
    def flush(self) -> None: ...
    def shutdown(self) -> None: ...


class _NoopScope:
    correlation = None
    def success(self, attributes: Optional[Dict[str, AttributeValue]] = None) -> None:
        pass

    def failure(self, error: BaseException) -> None:
        pass

    def activate(self):
        pass

    def deactivate(self):
        pass

    def cancelled(self, attributes=None):
        pass


class NoopRuntimeTelemetry:
    def start(self, operation: RuntimeOperation) -> RuntimeTelemetryScope:
        return _NoopScope()

    def flush(self) -> None:
        pass

    def inject(self, carrier: Dict[str, str]) -> None:
        pass

    def shutdown(self) -> None:
        pass


NOOP_RUNTIME_TELEMETRY = NoopRuntimeTelemetry()


def inject_runtime_context(
    telemetry: Optional[RuntimeTelemetry], carrier: Dict[str, str],
) -> Dict[str, str]:
    """Fail-open W3C propagation hook owned by transports such as TFP."""
    if telemetry is None:
        return carrier
    try:
        inject = getattr(telemetry, "inject", None)
        if inject is not None:
            inject(carrier)
    except BaseException:
        pass
    return carrier


class _FailOpenScope:
    def __init__(self, delegate: RuntimeTelemetryScope):
        self._delegate = delegate
        self._ended = False

    @property
    def correlation(self):
        try:
            return getattr(self._delegate, 'correlation', None)
        except Exception:
            return None

    def activate(self):
        try:
            method = getattr(self._delegate, 'activate', None)
            if method is not None:
                method()
        except BaseException:
            pass

    def deactivate(self):
        try:
            method = getattr(self._delegate, 'deactivate', None)
            if method is not None:
                method()
        except BaseException:
            pass

    def cancelled(self, attributes=None):
        if self._ended:
            return
        self._ended = True
        try:
            method = getattr(self._delegate, 'cancelled', None)
            def record_success():
                if method is not None:
                    method(attributes)
                    return
                import asyncio
                self._delegate.failure(asyncio.CancelledError())

            record_success()
        except BaseException:
            pass

    def success(self, attributes: Optional[Dict[str, AttributeValue]] = None) -> None:
        if self._ended:
            return
        self._ended = True
        try:
            self._delegate.success(attributes)
        except BaseException:
            pass

    def failure(self, error: BaseException) -> None:
        if self._ended:
            return
        self._ended = True
        try:
            self._delegate.failure(error)
        except BaseException:
            pass


def start_runtime_operation(
    telemetry: Optional[RuntimeTelemetry], operation: RuntimeOperation,
) -> RuntimeTelemetryScope:
    if telemetry is None:
        return _NoopScope()
    try:
        return _FailOpenScope(telemetry.start(operation.safe()))
    except BaseException:
        return _NoopScope()


async def observe_runtime_operation(
    telemetry: Optional[RuntimeTelemetry],
    operation: RuntimeOperation,
    work: Callable[[], Awaitable[T]],
    completion: Optional[Callable[[T], Dict[str, AttributeValue]]] = None,
) -> T:
    scope = start_runtime_operation(telemetry, operation)
    try:
        result = await work()
        def attributes():
            if completion:
                return completion(result)
            return None

        scope.success(attributes())
        return result
    except BaseException as error:
        scope.failure(error)
        raise


def observe_runtime_operation_sync(
    telemetry: Optional[RuntimeTelemetry],
    operation: RuntimeOperation,
    work: Callable[[], T],
    completion: Optional[Callable[[T], Dict[str, AttributeValue]]] = None,
) -> T:
    """Observe synchronous runtime work without changing its result or failure."""
    scope = start_runtime_operation(telemetry, operation)
    try:
        result = work()
        def attributes():
            if completion:
                return completion(result)
            return None

        scope.success(attributes())
        return result
    except BaseException as error:
        scope.failure(error)
        raise
