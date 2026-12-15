"""Invocation-owned Checker presentations; no Context or raw-secret cache."""
from collections.abc import Mapping
from copy import copy
from dataclasses import dataclass, fields, is_dataclass
from datetime import date, datetime, time
from decimal import Decimal
from enum import Enum
from hashlib import sha256
import json
from math import isfinite
import re

from teaql.core.value import Timestamp, Value
from .audit import _mask
from .log_privacy import REDACTED, credential_name, plaintext_enabled


@dataclass(frozen=True, repr=False)
class _Presentation:
    input_signature: str
    system_signature: str
    message_signature: str
    safe_input: object
    safe_system: object
    safe_message: object
    input_length: int
    model_mask: bool
    credential: bool
    automatic_message: bool


class _CheckBatch(list):
    # Raw strings live only in this invocation's argument, never in Context,
    # result presentation metadata or the exception's retained violations.
    __slots__ = ("owner", "scope", "configuration")

    def __init__(self, results, owner, scope, configuration=None):
        super().__init__(clone(result) for result in results)
        self.owner, self.scope = owner, scope
        self.configuration = configuration
        for result in self:
            if not result.entity_type or not result.entity_type.strip():
                result.entity_type = owner


def clone(result):
    # Copy the seven public fields and private safe presentation, not their
    # caller-owned nested values. Projection makes independent value snapshots.
    return copy(result)


def _raw(value, seen=None, depth=0):
    if isinstance(value, Value):
        value = value.val
    if value is None or type(value) in (str, int, bool):
        return value
    if type(value) is float:
        if isfinite(value):
            return value
        return str(value)
    if type(value) is Decimal:
        if value.is_finite():
            return value
        return str(value)
    if type(value) in (date, datetime, time):
        return value
    if isinstance(value, Timestamp):
        return value.millis
    if isinstance(value, Enum):
        return _raw(value.value, seen, depth + 1)
    if depth >= 32:
        return REDACTED
    if seen is None:
        seen = set()
    if id(value) in seen:
        return REDACTED
    seen.add(id(value))
    try:
        if isinstance(value, Mapping):
            def public_key(k):
                if isinstance(k, str):
                    return k
                return '[key]'

            return {public_key(k): _raw(v, seen, depth + 1)
                    for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            return [_raw(v, seen, depth + 1) for v in value]
        if is_dataclass(value) and not isinstance(value, type):
            return {f.name: _raw(getattr(value, f.name), seen, depth + 1) for f in fields(value)}
        return REDACTED  # Do not call arbitrary application __str__/__repr__.
    finally:
        seen.remove(id(value))


def _signature(value):
    def typed(v):
        # Tag every node, including containers. A user dictionary containing a
        # "$decimal"/"$date" key must not collide with a native scalar snapshot.
        if v is None:
            return ["null"]
        if type(v) is str:
            return ["string", v]
        if type(v) is bool:
            return ["bool", v]
        if type(v) is int:
            return ["integer", str(v)]
        if type(v) is float:
            return ["float", v.hex()]
        if type(v) is Decimal:
            return ["decimal", str(v)]
        if type(v) in (date, datetime, time):
            return [type(v).__name__, v.isoformat()]
        if isinstance(v, dict):
            return ["object", [[key, typed(child)] for key, child in sorted(v.items())]]
        if isinstance(v, list):
            return ["array", [typed(child) for child in v]]
        raise TypeError("unexpected diagnostic snapshot type")
    encoded = json.dumps(typed(value), ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    return sha256(encoded.encode()).hexdigest()


def _spellings(name):
    words = name.split("_")
    camel = words[0] + "".join(w[:1].upper() + w[1:] for w in words[1:])
    return {name, camel, camel[:1].upper() + camel[1:]}


def _property(entity, name):
    return next((p for p in getattr(entity, "properties", ())
                 if name in _spellings(p.name) | {p.column_name_val}), None)


def _relation(entity, name):
    return next((r for r in getattr(entity, "relations", ()) if name in _spellings(r.name)), None)


def _field_policy(entity, name):
    prop = _property(entity, name)
    def property_names():
        if prop:
            return {prop.name, prop.column_name_val}
        return set()

    names = {name} | (property_names())
    credential = any(credential_name(n) for n in names) or getattr(prop, "log_policy_val", None) == "credential"
    masked = bool(names & set(getattr(entity, "audit_mask_fields_val", ()))) or getattr(prop, "log_policy_val", None) == "masked"
    return masked, credential


def _at(entity, segments, resolve):
    names = [str(value) for kind, value in segments if kind == "property"]
    masked = False
    credential = any(credential_name(n) for n in names)
    current = entity
    for index, name in enumerate(names):
        relation = _relation(current, name)
        m, c = _field_policy(current, name)
        masked, credential = masked or m, credential or c
        if relation:
            # A real relation wins over a declaring type's same-named scalar.
            current = None
            if resolve:
                current = resolve(relation.target_entity)
            continue
        if _property(current, name):
            # A scalar JSON field is not another namespace of its owner.
            current = None
            continue
        if index == 0 and len(names) > 1:
            # Declaring child types can carry an already-prefixed graph path.
            m, c = _field_policy(current, names[-1])
            masked, credential = masked or m, credential or c
        current = None
    return masked, credential, current


def _masked(value):
    if value is None or value == REDACTED:
        return value
    if isinstance(value, list):
        return [_masked(v) for v in value]
    if isinstance(value, dict):
        return REDACTED
    return _mask(str(value))  # Only normalized, known native scalar types reach here.


def _project_value(value, entity=None, resolve=None, *, allow=False, masked=False, credential=False):
    if value is None:
        return None
    if credential:
        return REDACTED
    if masked and not allow:
        return _masked(value)
    if isinstance(value, dict):
        result = {}
        for key, child in value.items():
            m, c = _field_policy(entity, key)
            relation = _relation(entity, key)
            target = None
            if relation and resolve:
                target = resolve(relation.target_entity)
            result[key] = _project_value(child, target, resolve, allow=allow, masked=m, credential=c)
        return result
    if isinstance(value, list):
        return [_project_value(v, entity, resolve, allow=allow) for v in value]
    return value


def _changed_strings(raw, safe):
    if isinstance(raw, str):
        if raw and raw != safe:
            return [raw]
        return []
    if isinstance(raw, dict):
        def safe_property(key):
            if isinstance(safe, dict):
                return safe.get(key)
            return None

        return [s for key, value in raw.items() for s in _changed_strings(value, safe_property(key))]
    if isinstance(raw, list):
        def safe_item(i):
            if isinstance(safe, list) and i < len(safe):
                return safe[i]
            return None

        return [s for i, value in enumerate(raw) for s in _changed_strings(value, safe_item(i))]
    return []


def capture(record, resolve, owner):
    """Return force-safe and debug-sensitive strings as invocation arguments."""
    value = _raw(record)
    entity = None
    if resolve:
        entity = resolve(owner)
    safe = _project_value(value, entity, resolve)
    debug = _project_value(value, entity, resolve, allow=True)
    return tuple(_changed_strings(value, safe)), tuple(_changed_strings(value, debug))


def _scrub(text, secrets):
    if not isinstance(text, str):
        return text
    variants = set()
    for secret in secrets:
        if not secret:
            continue
        variants.add(secret)
        variants.add(json.dumps(secret, ensure_ascii=True)[1:-1])
        variants.add(json.dumps(secret, ensure_ascii=False)[1:-1])
    if not variants:
        return text
    return re.sub("|".join(re.escape(s) for s in sorted(variants, key=len, reverse=True)), lambda _: REDACTED, text)


def _system(value, secrets, credential=False):
    # Numeric bounds and public rule vocabulary are not secret input echoes.
    if isinstance(value, str):
        if credential:
            return REDACTED
        return _scrub(value, secrets)
    if isinstance(value, dict):
        return {k: _system(v, secrets, credential or credential_name(k)) for k, v in value.items()}
    if isinstance(value, list):
        return [_system(v, secrets, credential) for v in value]
    return value


def _rule_key(rule):
    rule = getattr(rule, "value", rule)
    keys = {"REQUIRED": "required", "MIN": "min", "MAX": "max", "MIN_STR_LEN": "minLength",
            "MIN_LENGTH": "minLength", "MAX_STR_LEN": "maxLength", "MAX_LENGTH": "maxLength"}
    return "checker." + keys.get(str(rule).upper(), str(rule).lower())


def _render(template, values, secrets, builtin):
    # Scrub only free-form literals, before typed substitutions. A password "1"
    # cannot redact a numeric bound 1000, canonical path or built-in vocabulary.
    pattern = re.compile(r"\{(location|system|input|input_len)\}")
    def render_literal(literal):
        if builtin:
            return literal
        return _scrub(literal, secrets)

    parts, start = [], 0
    for match in pattern.finditer(template):
        parts.extend([render_literal(template[start:match.start()]), str(values[match[1]])])
        start = match.end()
    parts.append(render_literal(template[start:]))
    return "".join(parts)


def project(result, *, resolve=None, owner=None, scope=((), ()), catalog=None, locale=None, force_safe=False,
            natural_config=None, warnings=None, natural_origin=None):
    from .i18n import I18nCatalog
    output = clone(result)
    raw_input, raw_system = _raw(result.input_value), _raw(result.system_value)
    previous = getattr(result, "_presentation", None)
    input_sig, system_sig = _signature(raw_input), _signature(raw_system)
    same_input = previous is not None and input_sig == previous.input_signature
    same_system = previous is not None and system_sig == previous.system_signature
    message_sig = _signature(result.message)
    same_message = previous is not None and message_sig == previous.message_signature
    def resolve_length():
        if same_input:
            return previous.input_length
        if isinstance(raw_input, (str, list, dict)):
            return len(raw_input)
        return 0

    length = resolve_length()
    allow = not force_safe and plaintext_enabled()
    segments = result.location.segments
    masked = False
    if previous:
        masked = previous.model_mask
    credential = False
    if previous:
        credential = previous.credential
    targets = []
    for name in dict.fromkeys(n for n in (owner, result.entity_type) if n):
        def resolve_field():
            if resolve:
                return resolve(name)
            return None

        m, c, target = _at(resolve_field(), segments, resolve)
        masked, credential = masked or m, credential or c
        targets.append(target)
    credential = credential or any(credential_name(str(v)) for k, v in segments if k == "property")
    def resolve_safe_input():
        if same_input:
            return _raw(previous.safe_input)
        return _raw(raw_input)

    safe_input = resolve_safe_input()
    display_input = _raw(raw_input)
    for target in targets or [None]:
        safe_input = _project_value(safe_input, target, resolve, masked=masked, credential=credential)
        display_input = _project_value(display_input, target, resolve, allow=allow, masked=masked, credential=credential)
    if not allow:
        display_input = _raw(safe_input)
    safe_secrets = tuple(scope[0]) + tuple(_changed_strings(raw_input, safe_input))
    def visible_scope():
        if allow:
            return scope[1]
        return scope[0]

    display_secrets = tuple(visible_scope()) + tuple(_changed_strings(raw_input, display_input))
    def previous_system():
        if same_system:
            return _raw(previous.safe_system)
        return raw_system

    safe_system = _system(previous_system(), safe_secrets, credential)
    def resolve_display_system():
        if allow:
            return _system(raw_system, display_secrets, credential)
        return _raw(safe_system)

    display_system = resolve_display_system()
    safe_secrets += tuple(_changed_strings(raw_system, safe_system))
    display_secrets += tuple(_changed_strings(raw_system, display_system))
    automatic = result.message is None or bool(same_message and previous.automatic_message)
    def render_messages():
        if natural_config is not None and automatic:
            from .checker_messages import render_natural
            def warning_set():
                if warnings is not None:
                    return warnings
                return set()

            safe_message, binding = render_natural(natural_config, result, input_value=safe_input, system_value=safe_system,
                length=length, secrets=safe_secrets, rule=_rule_key(result.rule_id), seen=warning_set(), forced=natural_origin)
            output._natural_presentation = binding
            display_message = safe_message
            return safe_message, display_message
        if catalog is not None and automatic:
            key = _rule_key(result.rule_id)
            template = catalog.message(locale, key)
            builtin = template == I18nCatalog.builtin().message(locale, key)
            values = {"location": result.location.native_path, "system": safe_system, "input": safe_input, "input_len": length}
            safe_message = _render(template, values, safe_secrets, builtin)
            values.update(system=display_system, input=display_input)
            display_message = _render(template, values, display_secrets, builtin)
            return safe_message, display_message
        # A previously unbound/plain diagnostic can acquire a stricter actual
        # request-owner policy. Cached safe text is not an authority to bypass it.
        def previous_message():
            if same_message:
                return previous.safe_message
            return result.message

        safe_message = _scrub(previous_message(), safe_secrets)
        def resolve_display_message():
            if allow:
                return _scrub(result.message, display_secrets)
            return safe_message

        display_message = resolve_display_message()
        return safe_message, display_message

    safe_message, display_message = render_messages()
    output.input_value, output.system_value, output.message = display_input, display_system, display_message
    output._presentation = _Presentation(_signature(display_input), _signature(display_system), _signature(display_message),
                                         _raw(safe_input), _raw(safe_system), safe_message, length, masked, credential, automatic)
    return output


def translate(catalog, result, locale, *, resolve=None, owner=None, scope=((), ()), natural_config=None, warnings=None, natural_origin=None):
    output = project(result, resolve=resolve, owner=owner, scope=scope, catalog=catalog, locale=locale,
                     natural_config=natural_config, warnings=warnings, natural_origin=natural_origin)
    result.input_value, result.system_value, result.message = output.input_value, output.system_value, output.message
    result._presentation = output._presentation
    if hasattr(output, "_natural_presentation"):
        result._natural_presentation = output._natural_presentation
    return result
