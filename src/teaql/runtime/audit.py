from dataclasses import dataclass, field
from enum import Enum
from inspect import isawaitable
from typing import Any, List, Optional


class MutationAuditKind(Enum):
    CREATED = "created"
    UPDATED = "updated"
    DELETED = "deleted"
    RECOVERED = "recovered"


@dataclass(frozen=True)
class AuditFieldChange:
    field: str
    old_value: Any = None
    new_value: Any = None


@dataclass(frozen=True)
class RawAuditEvent:
    kind: MutationAuditKind
    entity: str
    entity_id: Any
    changes: tuple[AuditFieldChange, ...]
    trace_chain: tuple[Any, ...] = field(default_factory=tuple)
    actor: Optional[str] = None
    category: Optional[str] = None
    mutation_governance: Any = None
    _intent_privacy: Any = field(default=None, repr=False, compare=False)

    def safe(self, mask_fields: List[str], max_length: Optional[int]) -> "SafeAuditEvent":
        from .log_privacy import plaintext_enabled
        return self._project(mask_fields, max_length, plaintext_enabled())

    def _runtime_log_safe(self, mask_fields: List[str], max_length: Optional[int]) -> "SafeAuditEvent":
        return self._project(mask_fields, max_length, False)

    def _project(self, mask_fields: List[str], max_length: Optional[int], allow: bool) -> "SafeAuditEvent":
        from .log_privacy import REDACTED, credential_name, payload_has_credentials, scrub, value_strings
        secrets = []
        fields = []
        for change in self.changes:
            value = None
            if not (change.new_value is None):
                value = str(getattr(change.new_value, 'val', change.new_value))
            credential = (credential_name(change.field)
                          or payload_has_credentials(change.new_value)
                          or payload_has_credentials(change.old_value))
            masked = credential or (change.field in mask_fields and not allow)
            if masked:
                secrets.extend(value_strings(change.old_value))
                secrets.extend(value_strings(change.new_value))
            if value is not None and masked:
                def resolve_value():
                    if credential:
                        return REDACTED
                    return _mask(value)

                value = resolve_value()
            truncated = value is not None and max_length is not None and len(value) > max_length
            if truncated:
                def truncated_value():
                    if max_length <= 3:
                        return '*' * max_length
                    return value[:max_length - 3] + '...'

                value = truncated_value()
            fields.append(SafeAuditField(change.field, value, masked, truncated))
        intent_values = secrets + value_strings(self.entity_id)
        if self._intent_privacy is not None:
            intent_values.extend(self._intent_privacy.secrets(allow))
        return SafeAuditEvent(
            self.kind, self.entity, self.entity_id, scrub(tuple(fields), secrets), scrub(self.trace_chain, intent_values),
            scrub(self.actor, intent_values), self.category, self.mutation_governance,
        )


@dataclass(frozen=True)
class SafeAuditField:
    field: str
    value: Optional[str]
    masked: bool
    truncated: bool


@dataclass(frozen=True)
class SafeAuditEvent:
    kind: MutationAuditKind
    entity: str
    entity_id: Any
    fields: tuple[SafeAuditField, ...]
    trace_chain: tuple[Any, ...] = field(default_factory=tuple)
    actor: Optional[str] = None
    category: Optional[str] = None
    mutation_governance: Any = None


def _mask(value: str) -> str:
    # Unicode scalar length, ASCII digits: the same contract as Rust and Go.
    if len(value) < 8 or (value.isascii() and value.isdigit()):
        return "*" * len(value)
    return value[:2] + "*" * (len(value) - 4) + value[-2:]


async def deliver(sink: Any, method: str, context: Any, event: Any) -> None:
    callback = getattr(sink, method)
    result = callback(context, event)
    if isawaitable(result):
        await result


class _CommittedAuditJournal:
    """Private journal owned by one SQL transaction, never by shared Context."""

    def __init__(self, context):
        from copy import copy
        self._events = []
        self._active = True
        view = copy(context)
        context._resources.setdefault('sql_logs', [])
        view._resources = dict(context._resources)
        view._audit_journal = self
        self.context = view

    def require_active(self):
        if not self._active:
            raise RuntimeError('SQL audit transaction is no longer writable')

    def queue(self, event, safe_event):
        from copy import deepcopy
        self.require_active()
        self._events.append((deepcopy(event), deepcopy(safe_event)))

    def discard(self):
        self._active = False
        self._events.clear()

    async def committed(self):
        self._active = False
        failures = []
        for event, safe in self._events:
            try:
                await self.context._deliver_audit_event(event, safe)
            except BaseException as error:
                failures.append(error)
        self._events.clear()
        if failures:
            from .graph_session import GraphCommittedError
            raise GraphCommittedError(failures)
