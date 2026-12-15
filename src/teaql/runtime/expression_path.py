"""Value-free native E traces with canonical first-failure and complete-attempt locations."""
from __future__ import annotations

from dataclasses import dataclass, replace

from .i18n import JsonFieldNamingProfile, ObjectLocation


@dataclass(frozen=True)
class ExpressionPath:
    root_expression: str
    profile: JsonFieldNamingProfile = JsonFieldNamingProfile.CAMEL_CASE
    location: ObjectLocation = ObjectLocation()
    steps: tuple[tuple[str, ObjectLocation], ...] = ()
    missing: int | None = None

    def member(self, name: str, method: str) -> ExpressionPath:
        return self._append(f"{method}()", self.location.property(name))

    def index(self, index: int, first: bool = False) -> ExpressionPath:
        def step_name():
            if first:
                return 'first()'
            return f'get({index})'

        return self._append(step_name(), self.location.index(index))

    def operation(self, call: str) -> ExpressionPath:
        return self._append(call, self.location)

    def _append(self, call: str, location: ObjectLocation) -> ExpressionPath:
        return replace(self, location=location, steps=self.steps + ((call, location),))

    def mark_missing(self) -> ExpressionPath:
        if self.missing is not None:
            return self
        return replace(self, missing=len(self.steps) - 1)

    def with_failure_from(self, failed: ExpressionPath) -> ExpressionPath:
        return replace(self, missing=failed.missing)

    def render(self, broken: bool = False) -> str:
        def marker(index):
            if broken and index == self.missing:
                return '<broken>'
            return ''

        return self.root_expression + "".join(
            f".{call}" + (marker(index))
            for index, (call, _) in enumerate(self.steps)
        )

    def diagnostic(self, fallback: str) -> dict:
        def resolve_failure():
            if self.missing is None:
                return self.location
            return self.steps[self.missing][1]

        failure = resolve_failure()
        last = None
        if failure.segments:
            last = failure.segments[-1]
        location = self._wire_location(failure)
        def last_property():
            if last and last[0] == 'property':
                return last[1]
            return fallback

        return {
            "code": "NOT_LOADED",
            "location": location,
            "instancePath": failure.instance_path_for(self.profile),
            "breakPoint": last_property(),
            "attemptedLocation": self._wire_location(self.location),
            "attemptedInstancePath": self.location.instance_path_for(self.profile),
            "breakPointIndex": max(0, len(failure.segments) - 1),
            "originalExpression": self.render(),
            "expressionWithBrokenPoint": self.render(True),
            "suggestedFix": {"action": "preload", "location": location},
        }

    @staticmethod
    def _wire_location(location: ObjectLocation) -> list[dict]:
        def segment_key(kind):
            if kind == 'index':
                return 'index'
            return 'name'

        return [
            {"kind": kind, segment_key(kind): value}
            for kind, value in location.segments
        ]


class TeaQLNotLoadedError(RuntimeError):
    def __init__(self, path: ExpressionPath, break_point: str):
        self.path = path
        self.break_point = break_point
        wire = self.to_wire()
        def segment_value(segment):
            if segment['kind'] == 'index':
                return segment['index']
            return segment['name']

        location = ObjectLocation(tuple(
            (segment["kind"], segment_value(segment))
            for segment in wire["location"]
        ))
        super().__init__(
            f"TeaQLNotLoadedError: access_path={location.native_path} break_point={wire['breakPoint']}"
            f" — select the missing field or relation expression={wire['expressionWithBrokenPoint']}"
        )

    @property
    def access_path(self) -> str:
        return self.path.location.model_path

    def with_path(self, path: ExpressionPath) -> TeaQLNotLoadedError:
        return TeaQLNotLoadedError(path.with_failure_from(self.path), self.break_point)

    def terminal(self, call: str) -> TeaQLNotLoadedError:
        return TeaQLNotLoadedError(self.path.operation(call), self.break_point)

    def to_wire(self) -> dict:
        return self.path.diagnostic(self.break_point)
