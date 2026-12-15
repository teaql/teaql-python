from abc import ABC, abstractmethod
from decimal import Decimal, InvalidOperation
from typing import List, Optional, Dict, Any, Tuple
from teaql.core.query import (
    SelectQuery, OrderBy, SortDirection, Aggregate, AggregateFunction
)
from teaql.core.mutation import (
    InsertCommand, UpdateCommand, DeleteCommand, RecoverCommand,
    BatchInsertCommand, BatchUpdateCommand, MutationRequest
)
from teaql.core.expr import (
    Expr, ColumnExpr, ValueExpr, FunctionExpr, BinaryExpr, SubQueryExpr,
    BetweenExpr, IsNullExpr, IsNotNullExpr, AndExpr, OrExpr, NotExpr,
    BinaryOp, ExprFunction
)
from teaql.core.value import Value, DataType
from teaql.core.mutation_version import next_mutation_version, validate_mutation_versions
from teaql.core.meta import EntityDescriptor, PropertyDescriptor
from .types import (
    DatabaseKind, CompiledQuery, SQLBindings, SqlCompileError,
    UnknownEntityError, UnknownFieldError, EmptyInListError,
    MissingIdPropertyError, MissingVersionPropertyError,
    EmptyMutationError, InvalidRecoverVersionError,
    UnsupportedSchemaTypeError, InvalidFunctionArgumentsError,
    InvalidSubQueryOperatorError
)

SQL_KEYWORDS = {
    "all", "alter", "and", "as", "asc", "between", "by", "case", "create", "delete", "desc",
    "distinct", "drop", "exists", "false", "from", "group", "having", "in", "insert", "into", "is",
    "join", "like", "limit", "not", "null", "offset", "on", "or", "order", "select", "set",
    "table", "true", "type", "union", "update", "values", "where",
}

def is_wrapped_identifier(ident: str) -> bool:
    return (ident.startswith('"') and ident.endswith('"')) or \
           (ident.startswith('`') and ident.endswith('`')) or \
           (ident.startswith('[') and ident.endswith(']'))

def needs_quoted_identifier(ident: str) -> bool:
    if not ident or ident.lower() in SQL_KEYWORDS:
        return True
    if not (ident[0] == '_' or ident[0].isalpha()):
        return True
    return any(not (ch == '_' or ch.isalnum()) for ch in ident)

def quote_identifier_if_needed(ident: str, quote: str) -> str:
    if is_wrapped_identifier(ident):
        return ident
    if needs_quoted_identifier(ident):
        escaped = ident.replace(quote, quote + quote)
        return f"{quote}{escaped}{quote}"
    return ident

class SqlDialect(ABC):
    @abstractmethod
    def kind(self) -> DatabaseKind:
        pass

    @abstractmethod
    def quote_ident(self, ident: str) -> str:
        pass

    @abstractmethod
    def placeholder(self, index: int) -> str:
        pass

    def schema_setup_sqls(self) -> List[str]:
        return []

    def normalize_decimal(self, value):
        if not isinstance(value, (str, Decimal)):
            raise ValueError("exact Decimal readback requires text or Decimal")
        try:
            result = Decimal(value)
        except InvalidOperation:
            raise ValueError("invalid exact Decimal readback") from None
        if not result.is_finite():
            raise ValueError("invalid exact Decimal readback")
        return result

    def relation_top_n_policy(self) -> str:
        return "window"

    def schema_indexes_sqls(self, entity: EntityDescriptor) -> List[str]:
        table_name = getattr(entity, 'table_name_val', entity._name)
        statements = []
        for prop in getattr(entity, 'properties', []):
            name = getattr(prop, 'name', '')
            if not (name.endswith('_id') or name.endswith('Id')):
                continue
            column = getattr(prop, 'column_name_val', name)
            index_name = f"idx_{table_name}_{column}_id_desc"
            statements.append(
                f"CREATE INDEX IF NOT EXISTS {self.quote_ident(index_name)} ON "
                f"{self.quote_ident(table_name)} "
                f"({self.quote_ident(column)}, {self.quote_ident('id')} DESC)"
            )
        return statements

    def schema_type_sql(self, data_type: DataType, property_desc: PropertyDescriptor) -> str:
        if data_type == DataType.Bool: return "BOOLEAN"
        if data_type in (DataType.I64, DataType.U64): return "INTEGER"
        if data_type == DataType.F64: return "REAL"
        if data_type == DataType.Decimal: return "NUMERIC"
        if data_type == DataType.Text: return "VARCHAR(255)"
        if data_type == DataType.Time: return "TIME"
        if data_type in (DataType.LargeText, DataType.Json, DataType.Date, DataType.Timestamp): return "TEXT"
        raise UnsupportedSchemaTypeError(data_type)

    def column_definition_sql(self, property_desc: PropertyDescriptor) -> str:
        parts = [
            self.quote_ident(getattr(property_desc, 'column_name_val', property_desc.name)),
            self.schema_type_sql(property_desc.property_type, property_desc)
        ]
        is_id = getattr(property_desc, '_is_id', False)
        if is_id:
            parts.append("PRIMARY KEY")
        
        nullable = getattr(property_desc, 'nullable', True)
        if is_id or not nullable:
            parts.append("NOT NULL")
            
        return " ".join(parts)

    def compile_create_table(self, entity: EntityDescriptor) -> str:
        columns = [self.column_definition_sql(p) for p in getattr(entity, 'properties', [])]
        columns_str = ", ".join(columns)
        table_name = getattr(entity, 'table_name_val', entity._name)
        return f"CREATE TABLE IF NOT EXISTS {self.quote_ident(table_name)} ({columns_str})"

    def compile_select(self, entity: EntityDescriptor, query: SelectQuery) -> CompiledQuery:
        params = SQLBindings()
        sql = self.compile_select_sql(entity, query, params)
        query_comment = query.comment_text
        return CompiledQuery(sql=sql, params=params, comment=query_comment)

    def compile_select_sql(self, entity: EntityDescriptor, query: SelectQuery, params: List[Value]) -> str:
        if isinstance(params, SQLBindings) and (query.raw_sql is not None or query.raw_sql_search_criteria
                                               or query.raw_projections or query.dynamic_properties):
            params.trusted = False
        if query.raw_sql is not None:
            return query.raw_sql
            
        table_name = getattr(entity, 'table_name_val', entity._name)
        projection = self.compile_projection(entity, query, params)

        partitioned = query.partition_by is not None and query.slice is not None
        if partitioned:
            partition_column = self.column_sql(entity, query.partition_by)
            window_order = ""
            if query.order_by_items:
                order_by = ", ".join(self.order_by_sql(entity, order, params) for order in query.order_by_items)
                window_order = f" ORDER BY {order_by}"
            rank = self.quote_ident("__teaql_partition_rank")
            projection += f", ROW_NUMBER() OVER (PARTITION BY {partition_column}{window_order}) AS {rank}"
        
        sql = f"SELECT {projection} FROM {self.quote_ident(table_name)}"
        where_parts = []
        if query.filter_expr is not None:
            where_parts.append(self.compile_expr(entity, query.filter_expr, params))
        
        if query.search_with_text is not None:
            # Need to know which fields are searchable (Text type)
            like_value = f"%{query.search_with_text}%"
            search_parts = []
            for prop in getattr(entity, 'properties', []):
                if prop.property_type == DataType.Text:
                    self.bind_field(params, Value.Text(like_value), entity, prop.name)
                    search_parts.append(f"{self.quote_ident(prop.column_name_val)} LIKE {self.placeholder(len(params))}")
            if search_parts:
                where_parts.append("(" + " OR ".join(search_parts) + ")")
                
        where_parts.extend(query.raw_sql_search_criteria)
        if where_parts:
            sql += " WHERE " + " AND ".join(where_parts)

        # Window ranks apply to the grouped, HAVING-filtered result. Returning
        # the partition wrapper first silently collapses aggregate rows and
        # drops HAVING bindings on both root and loaded-relation queries.
        if query.group_by_items:
            group_by = ", ".join(self.column_sql(entity, field) for field in query.group_by_items)
            sql += f" GROUP BY {group_by}"

        if query.having_expr is not None:
            having_sql = self.compile_expr(entity, query.having_expr, params)
            sql += f" HAVING {having_sql}"

        if partitioned:
            rank = self.quote_ident("__teaql_partition_rank")
            predicates = [f"{rank} > {query.slice.offset}"]
            if query.slice.limit is not None:
                predicates.append(f"{rank} <= {query.slice.offset + query.slice.limit}")
            alias = self.quote_ident("__teaql_partitioned")
            return f"SELECT * FROM ({sql}) AS {alias} WHERE {' AND '.join(predicates)} ORDER BY {rank}"
            
        if query.order_by_items:
            order_by = ", ".join(self.order_by_sql(entity, order, params) for order in query.order_by_items)
            sql += f" ORDER BY {order_by}"
            
        if query.slice is not None:
            if query.slice.limit is not None:
                sql += f" LIMIT {query.slice.limit}"
            if query.slice.offset > 0:
                sql += f" OFFSET {query.slice.offset}"
                
        return sql

    @staticmethod
    def _mutation_scalar_value(prop, raw):
        value = Value.from_any(raw)
        kind = prop.property_type
        if value.is_null() or (kind not in (DataType.I64, DataType.U64)
                and str(kind).lower() not in ("i64", "u64", "integer", "long")):
            return value
        unsigned = kind == DataType.U64 or str(kind).lower() == "u64"
        def resolve_integer():
            if unsigned:
                return value.try_u64()
            if prop._is_int32 or str(kind).lower() == 'integer':
                return value.try_i32()
            return value.try_i64()

        integer = resolve_integer()
        if integer is None:
            raise ValueError(f"invalid integral mutation field {prop.name}")
        # Exact Decimal integers are legal Fix output. Bind their integer
        # value, not a scaled string which SQLite may store as rounded REAL.
        if unsigned:
            return Value.U64(integer)
        return Value.I64(integer)

    def compile_insert(self, entity: EntityDescriptor, command: InsertCommand) -> CompiledQuery:
        columns = []
        placeholders = []
        params = SQLBindings()
        for prop in getattr(entity, 'properties', []):
            prop_name = getattr(prop, 'name', None)
            if prop_name in command.values:
                columns.append(self.quote_ident(prop.column_name_val))
                val = self._mutation_scalar_value(prop, command.values[prop_name])
                if val._data is None:
                    ptype = getattr(prop, 'property_type', None) or getattr(prop, 'data_type', DataType.Text)
                    val = Value.TypedNull(ptype)
                self.bind_field(params, val, entity, prop_name)
                placeholders.append(self.placeholder(len(params)))
                
        if not columns:
            raise EmptyMutationError("insert")
            
        table_name = getattr(entity, 'table_name_val', entity._name)
        sql = f"INSERT INTO {self.quote_ident(table_name)} ({', '.join(columns)}) VALUES ({', '.join(placeholders)})"
        return CompiledQuery(sql=sql, params=params)

    def compile_update(self, entity: EntityDescriptor, command: UpdateCommand) -> CompiledQuery:
        validate_mutation_versions(command)
        id_property = next((p for p in getattr(entity, 'properties', [])
                            if getattr(p, '_is_id', False) or getattr(p, 'is_id_val', False)), None)
        if not id_property:
            raise MissingIdPropertyError(entity._name)
            
        assignments = []
        params = SQLBindings()
        for prop in getattr(entity, 'properties', []):
            if getattr(prop, '_is_id', False) or getattr(prop, 'is_id_val', False):
                continue
            is_version = getattr(prop, '_is_version', False) or getattr(prop, 'is_version_val', False)
            if is_version and command.expected_version_val is not None:
                continue
            prop_name = getattr(prop, 'name', None)
            if prop_name in command.values:
                val = self._mutation_scalar_value(prop, command.values[prop_name])
                if val._data is None:
                    ptype = getattr(prop, 'property_type', None) or getattr(prop, 'data_type', DataType.Text)
                    val = Value.TypedNull(ptype)
                self.bind_field(params, val, entity, prop_name)
                assignments.append(f"{self.quote_ident(prop.column_name_val)} = {self.placeholder(len(params))}")
        version_property = next((p for p in getattr(entity, 'properties', [])
                                 if getattr(p, '_is_version', False) or getattr(p, 'is_version_val', False)), None)
        if command.expected_version_val is not None:
            if not version_property:
                raise MissingVersionPropertyError(entity._name)
            self.bind_field(params, Value.I64(next_mutation_version("update", command.expected_version_val)), entity, version_property.name)
            assignments.append(f"{self.quote_ident(version_property.column_name_val)} = {self.placeholder(len(params))}")
            
        if not assignments:
            raise EmptyMutationError("update")
            
        self.bind_field(params, command.id, entity, id_property.name)
        predicates = [f"{self.quote_ident(id_property.column_name_val)} = {self.placeholder(len(params))}"]
        
        if command.expected_version_val is not None:
            self.bind_field(params, Value.I64(command.expected_version_val), entity, version_property.name)
            predicates.append(f"{self.quote_ident(version_property.column_name_val)} = {self.placeholder(len(params))}")
            
        table_name = getattr(entity, 'table_name_val', entity._name)
        sql = f"UPDATE {self.quote_ident(table_name)} SET {', '.join(assignments)} WHERE {' AND '.join(predicates)}"
        return CompiledQuery(sql=sql, params=params)
        
    def compile_delete(self, entity: EntityDescriptor, command: DeleteCommand) -> CompiledQuery:
        validate_mutation_versions(command)
        id_property = next((p for p in getattr(entity, 'properties', []) if getattr(p, 'is_id_val', False) or getattr(p, '_is_id', False)), None)
        if not id_property:
            raise MissingIdPropertyError(entity._name)
            
        params = SQLBindings()
        table_name = getattr(entity, 'table_name_val', entity._name)
        version_property = next((p for p in getattr(entity, 'properties', []) if getattr(p, 'is_version_val', False) or getattr(p, '_is_version', False)), None)
        
        if command.soft_delete:
            if not version_property:
                raise MissingVersionPropertyError(entity._name)
            def bind_version():
                if command.expected_version_val is not None:
                    self.bind_field(params, Value.I64(next_mutation_version("delete", command.expected_version_val)), entity, version_property.name)
                    return
                self.bind_field(params, Value.I64(-1), entity, version_property.name)

            bind_version()
                
            self.bind_field(params, command.id, entity, id_property.name)
            predicates = [f"{self.quote_ident(id_property.column_name_val)} = {self.placeholder(len(params))}"]
            
            def bind_version():
                if command.expected_version_val is not None:
                    self.bind_field(params, Value.I64(command.expected_version_val), entity, version_property.name)
                    predicates.append(f"{self.quote_ident(version_property.column_name_val)} = {self.placeholder(len(params))}")
                    return
                predicates.append(f"{self.quote_ident(version_property.column_name_val)} > 0")

            bind_version()
                
            sql = f"UPDATE {self.quote_ident(table_name)} SET {self.quote_ident(version_property.column_name_val)} = {self.placeholder(1)} WHERE {' AND '.join(predicates)}"
            return CompiledQuery(sql=sql, params=params)
            
        self.bind_field(params, command.id, entity, id_property.name)
        predicates = [f"{self.quote_ident(id_property.column_name_val)} = {self.placeholder(len(params))}"]
        
        if command.expected_version_val is not None:
            if not version_property:
                raise MissingVersionPropertyError(entity._name)
            self.bind_field(params, Value.I64(command.expected_version_val), entity, version_property.name)
            predicates.append(f"{self.quote_ident(version_property.column_name_val)} = {self.placeholder(len(params))}")
            
        sql = f"DELETE FROM {self.quote_ident(table_name)} WHERE {' AND '.join(predicates)}"
        return CompiledQuery(sql=sql, params=params)
        
    def compile_recover(self, entity: EntityDescriptor, command: RecoverCommand) -> CompiledQuery:
        next_version = next_mutation_version("recover", command.expected_version_val)
            
        id_property = next((p for p in getattr(entity, 'properties', []) if getattr(p, 'is_id_val', False) or getattr(p, '_is_id', False)), None)
        if not id_property:
            raise MissingIdPropertyError(entity._name)
            
        version_property = next((p for p in getattr(entity, 'properties', []) if getattr(p, 'is_version_val', False) or getattr(p, '_is_version', False)), None)
        if not version_property:
            raise MissingVersionPropertyError(entity._name)
            
        params = SQLBindings()
        self.bind_field(params, Value.I64(next_version), entity, version_property.name)
        self.bind_field(params, command.id, entity, id_property.name)
        self.bind_field(params, Value.I64(command.expected_version_val), entity, version_property.name)
        
        table_name = getattr(entity, 'table_name_val', entity._name)
        sql = f"UPDATE {self.quote_ident(table_name)} SET {self.quote_ident(version_property.column_name_val)} = {self.placeholder(1)} WHERE {self.quote_ident(id_property.column_name_val)} = {self.placeholder(2)} AND {self.quote_ident(version_property.column_name_val)} = {self.placeholder(3)}"
        return CompiledQuery(sql=sql, params=params)
        
    def column_sql(self, entity: EntityDescriptor, field: str) -> str:
        prop = next((p for p in getattr(entity, 'properties', []) if getattr(p, 'name', None) == field), None)
        if not prop:
            raise UnknownFieldError(field)
        return self.quote_ident(prop.column_name_val)

    def order_by_sql(self, entity: EntityDescriptor, order_by: OrderBy, params: List[Value]) -> str:
        def order_field():
            if order_by.expr is not None:
                return self.compile_expr(entity, order_by.expr, params)
            return self.column_sql(entity, order_by.field_name)

        field = order_field()
        direction = 'DESC'
        if order_by.direction == SortDirection.Asc:
            direction = 'ASC'
        return f"{field} {direction}"
        
    def select_projection(self, entity: EntityDescriptor, query: SelectQuery, params: List[Value]) -> str:
        def property_projection(p):
            column = self.quote_ident(p.column_name_val)
            if p.column_name_val == p.name:
                return column
            return f'{column} AS {self.quote_ident(p.name)}'
            
        if not query.projection and not query.expr_projection and not query.raw_projections and not query.dynamic_properties:
            return ", ".join(property_projection(p) for p in getattr(entity, 'properties', []))
            
        parts = []
        projected_fields = list(query.projection)
        # Hydration must use an actual FK, not treat an omitted column as NULL.
        # Keep caller-owned query/projection unchanged.
        if not query.group_by_items:
            relation_names = [load.name for load in query.relations]
            relation_names += [aggregate.relation_name for aggregate in query.relation_aggregates]
            for name in relation_names:
                relation = entity.relation_by_name(name)
                if relation and not relation.is_many and relation.local_key not in projected_fields:
                    projected_fields.append(relation.local_key)
        for field in projected_fields:
            prop = next((p for p in getattr(entity, 'properties', []) if getattr(p, 'name', None) == field), None)
            if not prop:
                raise UnknownFieldError(field)
            parts.append(property_projection(prop))
            
        for proj in query.expr_projection:
            expr = self.compile_expr(entity, proj.expr, params)
            parts.append(f"{expr} AS {self.quote_ident(proj.alias)}")
            
        for proj in query.raw_projections + query.dynamic_properties:
            parts.append(f"{proj.raw_sql_segment} AS {self.quote_ident(proj.property_name)}")
            
        return ", ".join(parts)

    def aggregate_projection(self, entity: EntityDescriptor, query: SelectQuery, params: List[Value]) -> str:
        parts = []
        for field in query.group_by_items + query.projection:
            column = self.column_sql(entity, field)
            if column not in parts:
                parts.append(column)
                
        for proj in query.expr_projection:
            expr = self.compile_expr(entity, proj.expr, params)
            aliased = f"{expr} AS {self.quote_ident(proj.alias)}"
            if aliased not in parts:
                parts.append(aliased)
                
        for proj in query.raw_projections + query.dynamic_properties:
            aliased = f"{proj.raw_sql_segment} AS {self.quote_ident(proj.property_name)}"
            if aliased not in parts:
                parts.append(aliased)
                
        for agg in query.aggregates:
            field = '*'
            if not (agg.function == AggregateFunction.Count and agg.field == '*'):
                field = self.column_sql(entity, agg.field)
            func_sql = {
                AggregateFunction.Count: "COUNT",
                AggregateFunction.Sum: "SUM",
                AggregateFunction.Avg: "AVG",
                AggregateFunction.Min: "MIN",
                AggregateFunction.Max: "MAX",
                AggregateFunction.Stddev: "STDDEV",
                AggregateFunction.StddevPop: "STDDEV_POP",
                AggregateFunction.VarSamp: "VAR_SAMP",
                AggregateFunction.VarPop: "VAR_POP",
                AggregateFunction.BitAnd: "BIT_AND",
                AggregateFunction.BitOr: "BIT_OR",
                AggregateFunction.BitXor: "BIT_XOR",
            }[agg.function]
            call = 'COUNT(*)'
            if not (field == '*'):
                call = self.aggregate_call_sql(entity, func_sql, ColumnExpr(agg.field), params)
            parts.append(f"{call} AS {self.quote_ident(agg.alias)}")
            
        return ", ".join(parts)
        
    def compile_projection(self, entity: EntityDescriptor, query: SelectQuery, params: List[Value]) -> str:
        if not query.aggregates:
            return self.select_projection(entity, query, params)
        return self.aggregate_projection(entity, query, params)
            
    def field_log_policy(self, entity, field):
        from teaql.runtime.log_privacy import field_log_policy
        return field_log_policy(entity, field)

    def bind_field(self, params, value, entity, field):
        if isinstance(params, SQLBindings):
            params.append(value, self.field_log_policy(entity, field))
            return
        params.append(value)

    def expression_log_policy(self, entity, expr):
        def columns(node):
            if isinstance(node, ColumnExpr): return [node.name]
            if isinstance(node, FunctionExpr): return [name for arg in node.args for name in columns(arg)]
            if isinstance(node, BinaryExpr): return columns(node.left) + columns(node.right)
            if isinstance(node, BetweenExpr): return columns(node.expr) + columns(node.lower) + columns(node.upper)
            return []
        policies = [self.field_log_policy(entity, name) for name in columns(expr)]
        # No field metadata means inherit the surrounding comparison, not plain.
        return next((p for p in ('credential', 'unknown', 'masked', 'plain') if p in policies), None)

    def compile_expr(self, entity: EntityDescriptor, expr: Expr, params: List[Value]) -> str:
        if isinstance(params, SQLBindings):
            with params.policy(self.expression_log_policy(entity, expr)):
                return self._compile_expr(entity, expr, params)
        return self._compile_expr(entity, expr, params)

    def _compile_expr(self, entity: EntityDescriptor, expr: Expr, params: List[Value]) -> str:
        if isinstance(expr, ColumnExpr):
            return self.column_sql(entity, expr.name)
        if isinstance(expr, ValueExpr):
            params.append(expr.value)
            return self.placeholder(len(params))
        if isinstance(expr, FunctionExpr):
            return self.compile_function(entity, expr.function, expr.args, params)
        if isinstance(expr, BinaryExpr):
            if expr.op in (BinaryOp.In, BinaryOp.NotIn, BinaryOp.InLarge, BinaryOp.NotInLarge):
                return self.compile_in(entity, expr.left, expr.op, expr.right, params)
            original = getattr(expr.right, '_like_operand', None)
            if (isinstance(params, SQLBindings) and expr.op in (BinaryOp.Like, BinaryOp.NotLike)
                    and isinstance(expr.right, ValueExpr) and original is not None
                    and expr.right.value == original[1]):
                # Retain only an intact typed lowering, never infer from raw SQL
                # wildcards or reuse stale provenance after an AST rewrite.
                params._retain_intent_operand(original[0])
            lhs = self.compile_expr(entity, expr.left, params)
            rhs = self.compile_expr(entity, expr.right, params)
            op_str = {
                BinaryOp.Eq: "=", BinaryOp.Ne: "!=", BinaryOp.Gt: ">", BinaryOp.Gte: ">=",
                BinaryOp.Lt: "<", BinaryOp.Lte: "<=", BinaryOp.Like: "LIKE", BinaryOp.NotLike: "NOT LIKE"
            }[expr.op]
            return f"({lhs} {op_str} {rhs})"
        if isinstance(expr, SubQueryExpr):
            return self.compile_subquery(entity, expr.left, expr.op, expr.entity, expr.query, params)
        if isinstance(expr, BetweenExpr):
            e = self.compile_expr(entity, expr.expr, params)
            l = self.compile_expr(entity, expr.lower, params)
            u = self.compile_expr(entity, expr.upper, params)
            return f"({e} BETWEEN {l} AND {u})"
        if isinstance(expr, IsNullExpr):
            return f"({self.compile_expr(entity, expr.expr, params)} IS NULL)"
        if isinstance(expr, IsNotNullExpr):
            return f"({self.compile_expr(entity, expr.expr, params)} IS NOT NULL)"
        if isinstance(expr, AndExpr):
            return self.compile_joined(entity, expr.exprs, "AND", params)
        if isinstance(expr, OrExpr):
            return self.compile_joined(entity, expr.exprs, "OR", params)
        if isinstance(expr, NotExpr):
            return f"(NOT {self.compile_expr(entity, expr.expr, params)})"
        return ""

    def compile_function(self, entity: EntityDescriptor, function: ExprFunction, args: List[Expr], params: List[Value]) -> str:
        if function == ExprFunction.Soundex:
            if len(args) != 1: raise InvalidFunctionArgumentsError("SOUNDEX expects exactly one argument")
            return f"SOUNDEX({self.compile_expr(entity, args[0], params)})"
        if function == ExprFunction.Gbk:
            return self.compile_gbk_function(entity, args, params)
        if function == ExprFunction.Count and not args:
            return "COUNT(*)"
        func_map = {
            ExprFunction.Count: "COUNT", ExprFunction.Sum: "SUM", ExprFunction.Avg: "AVG",
            ExprFunction.Min: "MIN", ExprFunction.Max: "MAX", ExprFunction.Stddev: "STDDEV",
            ExprFunction.StddevPop: "STDDEV_POP", ExprFunction.VarSamp: "VAR_SAMP",
            ExprFunction.VarPop: "VAR_POP", ExprFunction.BitAnd: "BIT_AND",
            ExprFunction.BitOr: "BIT_OR", ExprFunction.BitXor: "BIT_XOR"
        }
        if function not in func_map:
            raise InvalidFunctionArgumentsError(f"Unsupported function: {function}")
        if len(args) != 1:
            raise InvalidFunctionArgumentsError(f"{func_map[function]} expects exactly one argument")
        return self.aggregate_call_sql(entity, func_map[function], args[0], params)

    def aggregate_call_sql(self, entity, function_name, argument, params):
        return f"{function_name}({self.compile_expr(entity, argument, params)})"
            
    def compile_gbk_function(self, entity: EntityDescriptor, args: List[Expr], params: List[Value]) -> str:
        if len(args) != 1:
            raise InvalidFunctionArgumentsError("GBK expects exactly one argument")
        return self.compile_expr(entity, args[0], params)
        
    def compile_subquery(self, entity: EntityDescriptor, left: Expr, op: BinaryOp, sub_entity: EntityDescriptor, query: SelectQuery, params: List[Value]) -> str:
        lhs = self.compile_expr(entity, left, params)
        def membership_operator():
            if op in (BinaryOp.In, BinaryOp.InLarge):
                return "IN"
            if op in (BinaryOp.NotIn, BinaryOp.NotInLarge):
                return "NOT IN"
            raise InvalidSubQueryOperatorError(str(op))

        operator = membership_operator()
        subquery = self.compile_select_sql(sub_entity, query, params)
        return f"({lhs} {operator} ({subquery}))"
        
    def compile_joined(self, entity: EntityDescriptor, parts: List[Expr], joiner: str, params: List[Value]) -> str:
        compiled = [self.compile_expr(entity, p, params) for p in parts]
        if len(compiled) == 1:
            return f"({' '.join([f' {joiner} '] * len(compiled)).join(compiled)})"
        return f"({f' {joiner} '.join(compiled)})"

    def compile_in(self, entity: EntityDescriptor, left: Expr, op: BinaryOp, right: Expr, params: List[Value]) -> str:
        lhs = self.compile_expr(entity, left, params)
        operator = 'NOT IN'
        if op in (BinaryOp.In, BinaryOp.InLarge):
            operator = 'IN'
        if isinstance(right, ValueExpr) and right.value._type_hint == DataType.Json and isinstance(right.value._data, list):
            values = right.value._data
            if not values:
                raise EmptyInListError()
            placeholders = []
            for v in values:
                def resolve_val_to_append():
                    if isinstance(v, Value):
                        return v
                    return Value.from_any(v)

                val_to_append = resolve_val_to_append()
                params.append(val_to_append)
                placeholders.append(self.placeholder(len(params)))
            return f"({lhs} {operator} ({', '.join(placeholders)}))"
        rhs = self.compile_expr(entity, right, params)
        return f"({lhs} {operator} ({rhs}))"
