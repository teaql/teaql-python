"""Log-only projections. Never modify execution parameters or stored values."""

import logging
import os
import re
import weakref
from copy import deepcopy
from dataclasses import dataclass, fields, is_dataclass, replace
from functools import lru_cache

PLAINTEXT_ENV = "TEAQL_ALLOW_SENSITIVE_PLAINTEXT_LOGS"
PLAINTEXT_ACK = "I_UNDERSTAND_SENSITIVE_DATA_MAY_BE_WRITTEN_TO_DISK"
REDACTED = "[REDACTED]"
SQL_REDACTED = "[REDACTED SQL; NOT REPLAYABLE]"
DEBUG_LABEL = "-- TeaQL DEBUG PLAINTEXT; EXPLICIT OPT-IN\n"


def label_debug_sql(sql):
    if not sql or sql.startswith(DEBUG_LABEL):
        return sql
    return DEBUG_LABEL + sql


@lru_cache(maxsize=1)
def _warn_plaintext():
    logging.getLogger("teaql.runtime").warning(
        "Sensitive plaintext logging enabled: application data may be written to disk. "
        "Authentication secrets remain redacted."
    )


def plaintext_enabled():
    enabled = os.environ.get(PLAINTEXT_ENV) == PLAINTEXT_ACK
    if enabled:
        _warn_plaintext()
    return enabled


def credential_name(name):
    normalized = re.sub(r"[^a-z0-9]", "", str(name).lower())
    return any(word in normalized for word in (
        "password", "passwd", "passphrase", "privatekey", "secret", "accesstoken",
        "refreshtoken", "idtoken", "apikey", "authorization", "credential",
        "sessiontoken", "magiclinktoken",
    ))


def payload_has_credentials(value):
    value = getattr(value, "val", value)
    if isinstance(value, dict):
        return any(credential_name(k) or payload_has_credentials(v) for k, v in value.items())
    if isinstance(value, (tuple, list)):
        return any(payload_has_credentials(v) for v in value)
    return False


def value_strings(value):
    value = getattr(value, "val", value)
    if isinstance(value, dict):
        return [s for v in value.values() for s in value_strings(v)]
    if isinstance(value, (tuple, list)):
        return [s for v in value for s in value_strings(v)]
    if value is None or value == '':
        return []
    return [str(value)]


def scrub(value, secrets, hide_all=False):
    """Copy annotations, removing known values even when embedded in intent."""
    if isinstance(value, str):
        if hide_all:
            if value:
                return REDACTED
            return value
        for secret in sorted(set(secrets), key=len, reverse=True):
            value = value.replace(secret, REDACTED)
        return value
    if isinstance(value, list):
        return [scrub(v, secrets, hide_all) for v in value]
    if isinstance(value, tuple):
        return tuple(scrub(v, secrets, hide_all) for v in value)
    if isinstance(value, dict):
        return {k: scrub(v, secrets, hide_all) for k, v in value.items()}
    if is_dataclass(value):
        return replace(value, **{f.name: scrub(getattr(value, f.name), secrets, hide_all)
                                 for f in fields(value) if f.init})
    return value


_projections = {}

def _remember_projection(projected, allow, alternative=None):
    key = id(projected)
    _projections[key] = (weakref.ref(projected, lambda _: _projections.pop(key, None)),
                         allow, deepcopy(projected), alternative)
    return projected

def _business_mask(value):
    from .audit import _mask
    value = getattr(value, 'val', value)
    if value is None:
        return None
    if isinstance(value, (tuple, list)):
        return [_business_mask(child) for child in value]
    if isinstance(value, dict):
        return REDACTED
    return _mask(str(value))

def _binding_policies(source):
    supplied = source.parameter_log_policies
    valid = supplied is not None and len(supplied) == len(source.params)
    credentials = credential_name(source.sql) and (source.sql_origin != 'generated' or not valid)
    policies = []
    for index, value in enumerate(source.params):
        policy = 'unknown'
        if valid:
            policy = supplied[index]
        if credentials or payload_has_credentials(value):
            policy = 'credential'
        def normalize_policy():
            if policy in ('plain', 'masked', 'credential'):
                return policy
            return 'unknown'

        policies.append(normalize_policy())
    return policies


def _is_masked(policy, allow):
    return policy in ('credential', 'unknown') or (not allow and policy != 'plain')


def field_log_policy(entity, name):
    """One classification for SQL binds and invocation-owned intent snapshots."""
    prop = None
    if entity:
        prop = entity.property_by_name(name)
    if credential_name(name) or (prop and credential_name(prop.column_name_val)):
        return 'credential'
    if entity is None or not entity.audit_mask_fields_declared:
        return 'unknown'
    if name in entity.audit_mask_fields_val:
        return 'masked'
    return getattr(prop, 'log_policy_val', 'unknown')


@dataclass(frozen=True, repr=False)
class _MutationIntentPrivacy:
    # Immutable strings only, no caller-owned Value/map references. This object
    # belongs to a native invocation or graph session, never to shared Context.
    bindings: tuple = ()

    def merge(self, other):
        return _MutationIntentPrivacy(self.bindings + other.bindings)

    def secrets(self, allow):
        return [text for policy, text in self.bindings if _is_masked(policy, allow)]

    @classmethod
    def capture(cls, data, resolve_entity):
        from teaql.core.mutation import MutationRequest
        if isinstance(data, MutationRequest):
            data = data._data
        if isinstance(data, list):
            result = cls()
            for child in data:
                result = result.merge(cls.capture(child, resolve_entity))
            return result
        descriptor = resolve_entity(data.entity)
        bindings = []
        for values in (getattr(data, 'values', {}), getattr(data, 'old_values', None) or {}):
            for name, value in values.items():
                policy = 'credential'
                if not (payload_has_credentials(value)):
                    policy = field_log_policy(descriptor, name)
                bindings.extend((policy, text) for text in value_strings(value))
        bindings.extend(('unknown', text) for text in value_strings(getattr(data, 'id', None)))
        return cls(tuple(bindings))


def sql_log_projection(entry, *, _intent_source=None, _intent_values=(), _intent_privacy=None, _allow_plaintext=None):
    """Source bindings are call-local runtime plumbing, never stored on a log entry."""
    def allow_plaintext():
        if _allow_plaintext is None:
            return plaintext_enabled()
        return _allow_plaintext

    allow = (allow_plaintext()) and entry.log_mode != 'masked'
    prior = _projections.get(id(entry))
    # Log entries are mutable: reuse only an unchanged projection. Weak references
    # keep this idempotence bookkeeping from retaining a long-running log history.
    if prior and prior[0]() is entry and prior[2] == entry:
        if not prior[1] or allow:
            return entry
        # Entries are mutable. Do not expose the cached safe alternative itself.
        if prior[3] is not None:
            return _remember_projection(deepcopy(prior[3]), False)
    projected = _project_with_policy(entry, allow, _intent_source, _intent_values, _intent_privacy)
    alternative = None
    if allow:
        alternative = _project_with_policy(entry, False, _intent_source, _intent_values, _intent_privacy)
    return _remember_projection(projected, allow, alternative)


def _project_with_policy(entry, allow, intent_source, intent_values, intent_privacy=None):
    from teaql.sql.types import DatabaseKind, render_log_sql, _sql_literal
    from teaql.core.value import Value
    supplied = entry.parameter_log_policies
    valid = supplied is None or len(supplied) == len(entry.params)
    # Compiler-owned bindings already identify individual credential fields. A
    # credential column elsewhere in the projection must not hide ordinary binds.
    # Unclassified/custom statements retain the conservative whole-SQL fallback.
    credentials = credential_name(entry.sql) and (
        entry.sql_origin != 'generated' or supplied is None or not valid)
    policies = _binding_policies(entry)
    masked = [_is_masked(policy, allow) for policy in policies]
    def project_parameter(index, value):
        if masked[index]:
            if policies[index] == 'masked':
                return _business_mask(value)
            return REDACTED
        return deepcopy(value)

    safe_values = [project_parameter(index, value) for index, value in enumerate(entry.params)]
    secrets = [text for index, value in enumerate(entry.params) if masked[index]
               for text in value_strings(value)]
    if intent_source is not None:
        source_policies = _binding_policies(intent_source)
        secrets.extend(text for index, value in enumerate(intent_source.params)
                       if _is_masked(source_policies[index], allow) for text in value_strings(value))
    intent_secrets = secrets + [text for value in intent_values for text in value_strings(value)]
    if intent_privacy is not None:
        intent_secrets.extend(intent_privacy.secrets(allow))
    # A copied/changed debug record has lost its reliable private alternative.
    # Its inherited intent may mention values absent from its own SQL bindings.
    unknown_debug_intent = not allow and entry.log_mode == 'debug-plaintext' and intent_source is None
    def intent(value):
        return scrub(value, intent_secrets, hide_all=unknown_debug_intent)
    bare = re.sub(r'\$[0-9]+', '?', entry.sql)
    unsafe = ((not allow or credentials) and entry.sql_origin != 'generated' and
              bool(re.search(r"['\"`$]|--|/\*|\b\d+\b|:[A-Za-z_]", bare)))
    def resolve_reason():
        if unsafe:
            return 'untrusted-literal-sql'
        if not valid:
            return 'policy-count-mismatch'
        return None

    reason = resolve_reason()
    rendered = SQL_REDACTED
    def infer_dialect():
        if re.search('\\$[0-9]+', entry.sql):
            return DatabaseKind.PostgreSql
        if '%s' in entry.sql:
            return DatabaseKind.MySql
        return DatabaseKind.Sqlite

    kind = entry.database_kind or (infer_dialect())
    if reason is None:
        try:
            def literal(index):
                value = safe_values[index]
                def resolve_value():
                    if isinstance(value, Value):
                        return value
                    return Value.from_any(value)

                value = resolve_value()
                def mask_suffix():
                    if masked[index]:
                        return ' /* masked */'
                    return ''

                return _sql_literal(value, kind) + (mask_suffix())
            rendered = render_log_sql(entry.sql, safe_values, kind, literal)
            def resolve_prefix():
                if allow:
                    if any(masked):
                        return '-- TeaQL DEBUG PLAINTEXT; EXPLICIT OPT-IN; PARTIALLY MASKED; NOT REPLAYABLE\n'
                    return DEBUG_LABEL
                return '-- TeaQL MASKED; NOT REPLAYABLE\n'

            prefix = (resolve_prefix())
            rendered = prefix + rendered
        except Exception:
            # Renderer failures must not echo source SQL, values, or exception text.
            rendered = SQL_REDACTED
            reason = 'unsupported-or-mismatched-bindings'
    def visible_sql():
        if unsafe:
            return SQL_REDACTED
        if entry.sql_origin == 'generated':
            return entry.sql
        return scrub(entry.sql, secrets)

    def log_mode():
        if allow:
            return 'debug-plaintext'
        return 'masked'

    def result_summary():
        if entry.result_count is not None:
            return f'{entry.result_count} rows returned'
        if entry.affected_rows is not None:
            return f'{entry.affected_rows} rows affected'
        return scrub(entry.result_summary, secrets, hide_all=unknown_debug_intent)

    projected = replace(entry, sql=visible_sql(),
                        params=safe_values, parameter_log_policies=policies, masked_parameters=masked,
                        debug_sql=rendered, pretty_sql=rendered, omission_reason=reason,
                        log_mode=log_mode(),
                        comment=intent(entry.comment), purpose=intent(entry.purpose),
                        audit_reason=intent(entry.audit_reason),
                        result_summary=(result_summary()),
                        trace_path=intent(entry.trace_path),
                        trace_chain=intent(entry.trace_chain),
                        mutation_lineage=intent(entry.mutation_lineage))
    return projected
