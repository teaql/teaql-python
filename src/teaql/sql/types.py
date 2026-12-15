from enum import Enum, auto
from dataclasses import dataclass
from typing import List, Optional
from datetime import date, datetime, time, timezone
from decimal import Decimal
import json
from contextlib import contextmanager
from teaql.core.value import Value, DataType, Timestamp

class DatabaseKind(Enum):
    PostgreSql = auto()
    Sqlite = auto()
    MySql = auto()

class SQLBindings(list):
    """Compiler-owned provenance; never supplied by incoming query payloads."""
    def __init__(self):
        super().__init__()
        self.policies = []
        self.current_policy = 'unknown'
        self.trusted = True
        self._intent_operands = []

    def append(self, value, policy=None):
        super().append(value)
        self.policies.append(policy or self.current_policy)

    def _retain_intent_operand(self, value):
        self._intent_operands.append((value, self.current_policy))

    @contextmanager
    def policy(self, policy):
        previous = self.current_policy
        self.current_policy = policy or previous
        try:
            yield
        finally:
            self.current_policy = previous

@dataclass
class CompiledQuery:
    sql: str
    params: List[Value]
    comment: Optional[str] = None
    parameter_log_policies: Optional[List[str]] = None
    sql_origin: Optional[str] = None

    def __post_init__(self):
        if isinstance(self.params, SQLBindings):
            self.parameter_log_policies = list(self.params.policies)
            def resolve_sql_origin():
                if self.params.trusted:
                    return 'generated'
                return None

            self.sql_origin = resolve_sql_origin()
            self._intent_operands = tuple(self.params._intent_operands)

    def sql_with_comment(self) -> str:
        if self.comment:
            escaped = self.comment.replace("*/", "* /")
            return f"/* {escaped} */ {self.sql}"
        return self.sql

    def debug_sql(self, dialect: DatabaseKind) -> str:
        if dialect == DatabaseKind.PostgreSql:
            return _replace_numbered_placeholders(self.sql_with_comment(), self.params, dialect)
        return _replace_positional_placeholders(self.sql_with_comment(), self.params, dialect)

def render_log_sql(sql, params, dialect, literal):
    """Use the normal dialect scanner, with complete bind accounting for logs."""
    if not sql.strip():
        raise ValueError('Missing SQL template')
    used = set()
    def checked(index):
        if index < 0 or index >= len(params):
            raise ValueError('SQL bind count mismatch')
        used.add(index)
        return literal(index)
    def resolve_scanner():
        if dialect == DatabaseKind.PostgreSql:
            return _replace_numbered_placeholders
        return _replace_positional_placeholders

    scanner = (resolve_scanner())
    rendered = scanner(sql, params, dialect, checked)
    if len(used) != len(params):
        raise ValueError('Unused SQL bindings')
    return rendered

def _replace_numbered_placeholders(sql: str, params: List[Value], dialect: DatabaseKind, literal=None) -> str:
    output, index, state = [], 0, "sql"
    while index < len(sql):
        char = sql[index]
        next_char = ''
        if index + 1 < len(sql):
            next_char = sql[index + 1]
        if state == "sql" and char == "'":
            output.append(char); state = "single"
            index += 1
            continue
        if state == "sql" and char == '"':
            output.append(char); state = "double"
            index += 1
            continue
        if state == "sql" and char == "-" and next_char == "-":
            output.extend("--"); index += 1; state = "line"
            index += 1
            continue
        if state == "sql" and char == "/" and next_char == "*":
            output.extend("/*"); index += 1; state = "block"
            index += 1
            continue
        if state == "single":
            output.append(char)
            if char == "'" and next_char == "'":
                output.append("'"); index += 1
                index += 1
                continue
            if char == "'":
                state = "sql"
            index += 1
            continue
        if state == "double":
            output.append(char)
            if char == '"' and next_char == '"':
                output.append('"'); index += 1
                index += 1
                continue
            if char == '"':
                state = "sql"
            index += 1
            continue
        if state == "line":
            output.append(char)
            if char in "\r\n": state = "sql"
            index += 1
            continue
        if state == "block":
            output.append(char)
            if char == "*" and next_char == "/": output.append("/"); index += 1; state = "sql"
            index += 1
            continue
        if char == "$" and next_char.isdigit():
            end = index + 1
            while end < len(sql) and sql[end].isdigit():
                end += 1
            parameter_index = int(sql[index + 1:end]) - 1
            def render_parameter():
                if literal:
                    return literal(parameter_index)
                if 0 <= parameter_index < len(params):
                    return _sql_literal(params[parameter_index], dialect)
                return sql[index:end]

            output.append(render_parameter())
            index = end
            continue
        output.append(char)
        index += 1
    if literal and state not in ('sql', 'line'):
        raise ValueError('Unclosed SQL token')
    return "".join(output)

def _replace_positional_placeholders(sql: str, params: List[Value], dialect: DatabaseKind, literal=None) -> str:
    output, index, parameter_index, state = [], 0, 0, "sql"
    while index < len(sql):
        char = sql[index]
        next_char = ''
        if index + 1 < len(sql):
            next_char = sql[index + 1]
        if state == "sql" and char == "'":
            output.append(char)
            state = "single_quote"
            index += 1
            continue
        if state == "sql" and char == '"':
            output.append(char)
            state = "double_quote"
            index += 1
            continue
        if state == "sql" and char == '`':
            output.append(char); state = "backtick"
            index += 1
            continue
        if state == "sql" and char == "-" and next_char == "-":
            output.extend((char, next_char)); index += 1; state = "line_comment"
            index += 1
            continue
        if state == "sql" and char == "/" and next_char == "*":
            output.extend((char, next_char)); index += 1; state = "block_comment"
            index += 1
            continue
        if state == "single_quote":
            output.append(char)
            if char == "'" and next_char == "'":
                output.append("'")
                index += 1
                index += 1
                continue
            if char == "'":
                state = "sql"
            index += 1
            continue
        if state == "double_quote":
            output.append(char)
            if char == '"' and next_char == '"':
                output.append('"'); index += 1
                index += 1
                continue
            if char == '"':
                state = "sql"
            index += 1
            continue
        if state == "line_comment":
            output.append(char)
            if char in "\r\n": state = "sql"
            index += 1
            continue
        if state == "backtick":
            output.append(char)
            if char == '`' and next_char == '`':
                output.append('`'); index += 1
                index += 1
                continue
            if char == '`':
                state = 'sql'
            index += 1
            continue
        if state == "block_comment":
            output.append(char)
            if char == "*" and next_char == "/":
                output.append("/"); index += 1; state = "sql"
            index += 1
            continue
        if (char == "?" or (dialect == DatabaseKind.MySql and char == "%" and next_char == "s")) and (literal or parameter_index < len(params)):
            def render_parameter():
                if literal:
                    return literal(parameter_index)
                return _sql_literal(params[parameter_index], dialect)

            output.append(render_parameter())
            parameter_index += 1
            if char == "%": index += 1
            index += 1
            continue
        output.append(char)
        index += 1
    if literal and state not in ('sql', 'line_comment'):
        raise ValueError('Unclosed SQL token')
    return "".join(output)

def _sql_literal(value: Value, dialect: DatabaseKind) -> str:
    raw = value.val
    if raw is None:
        return "NULL"
    if isinstance(raw, bool):
        if raw:
            return 'TRUE'
        return 'FALSE'
    if isinstance(raw, Decimal):
        # Match SQLite's exact text bind. An unquoted high-precision literal
        # would be parsed as REAL when replaying diagnostic SQL.
        if dialect == DatabaseKind.Sqlite:
            return _quote_sql_string(str(raw))
        return str(raw)
    if isinstance(raw, (int, float)):
        return str(raw)
    if isinstance(raw, time):
        literal = _quote_sql_string(raw.isoformat())
        if dialect == DatabaseKind.PostgreSql: return f"TIME {literal}"
        if dialect == DatabaseKind.MySql: return f"CAST({literal} AS TIME)"
        return literal
    if isinstance(raw, date):
        literal = _quote_sql_string(raw.isoformat())
        if dialect == DatabaseKind.PostgreSql: return f"DATE {literal}"
        if dialect == DatabaseKind.MySql: return f"CAST({literal} AS DATE)"
        return literal
    if isinstance(raw, Timestamp):
        if dialect == DatabaseKind.Sqlite: return str(raw.millis)
        instant = datetime.fromtimestamp(raw.millis / 1000, tz=timezone.utc)
        text = instant.strftime("%Y-%m-%d %H:%M:%S.%f")[:23]
        if dialect == DatabaseKind.PostgreSql: return f"TIMESTAMPTZ {_quote_sql_string(text + 'Z')}"
        return f"CAST({_quote_sql_string(text)} AS DATETIME(3))"
    if isinstance(raw, list):
        def as_value(item):
            if isinstance(item, Value):
                return item
            return Value.from_any(item)

        items = ", ".join(_sql_literal(as_value(item), dialect) for item in raw)
        if dialect == DatabaseKind.PostgreSql:
            return f'ARRAY[{items}]'
        return f'({items})'
    if isinstance(raw, dict):
        return _quote_sql_string(json.dumps(value.to_json_value(), separators=(",", ":"), sort_keys=True))
    return _quote_sql_string(str(raw))

def _quote_sql_string(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"

class SqlCompileError(Exception):
    pass

class UnknownEntityError(SqlCompileError):
    def __init__(self, entity: str):
        super().__init__(f"unknown entity: {entity}")

class UnknownFieldError(SqlCompileError):
    def __init__(self, field: str):
        super().__init__(f"unknown field: {field}")

class EmptyInListError(SqlCompileError):
    def __init__(self):
        super().__init__("IN requires at least one value")

class MissingIdPropertyError(SqlCompileError):
    def __init__(self, entity: str):
        super().__init__(f"entity {entity} has no id property")

class MissingVersionPropertyError(SqlCompileError):
    def __init__(self, entity: str):
        super().__init__(f"entity {entity} has no version property")

class EmptyMutationError(SqlCompileError):
    def __init__(self, kind: str):
        super().__init__(f"{kind} requires at least one writable field")

class InvalidRecoverVersionError(SqlCompileError):
    def __init__(self, version: int):
        super().__init__(f"recover requires a negative version, got {version}")

class UnsupportedSchemaTypeError(SqlCompileError):
    def __init__(self, data_type: DataType):
        super().__init__(f"unsupported schema type: {data_type}")

class InvalidFunctionArgumentsError(SqlCompileError):
    def __init__(self, message: str):
        super().__init__(message)

class InvalidSubQueryOperatorError(SqlCompileError):
    def __init__(self, operator: str):
        super().__init__(f"subquery does not support operator: {operator}")
