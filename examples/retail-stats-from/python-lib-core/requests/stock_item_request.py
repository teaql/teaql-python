from teaql.core.query import AggregateFunction, RelationAggregate, SelectQuery
from teaql.core.request_tree import QueryOperation
from teaql.core.dynamic_search import merge_generated_scalar_search
from generated_search_models import GENERATED_SEARCH_MODELS
from teaql.core.list import SmartList
from teaql.core.request_intent import QueryIntent
from teaql.runtime import EntityRoot
from teaql.data_service import QueryRequest
from copy import deepcopy
from teaql.core.expr import (
    begin_with, between, column, contain, end_with, eq, gt, gte,
    in_list, in_subquery, is_not_null, is_null, lt, lte, ne, not_begin_with,
    not_contain, not_end_with, not_in_list, not_in_subquery, value,
    sound_like,
)
from models.stock_item import _TeaqlFields, StockItem
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from requests.sales_line_request import SalesLineRequest

class QuerySelection(Protocol):
    query: SelectQuery

class StockItemRequest:
    def __init__(self, minimal=False):
        self.query = SelectQuery("StockItem")
        self._purpose = None
        self._comment = None
        self._page_count_alias = None
        self._page_count_method = None
        self._dynamic_search_warnings = []
        self.query.and_filter(gte("version", 1))
        if minimal:
            self.select_id()
            self.select_version()
        else:
            self.select_self_fields()

    def comment(self, c: str):
        self.query.comment(c)
        self._comment = c
        return self

    def filter_by_json(self, source, warn=None):
        kwargs = {} if warn is None else {"warn": warn}
        query, warnings = merge_generated_scalar_search(self.query, source, GENERATED_SEARCH_MODELS, **kwargs)
        self.query = query
        self._dynamic_search_warnings.extend(warnings)
        return self

    @property
    def dynamic_search_warnings(self):
        return tuple(dict(warning) for warning in self._dynamic_search_warnings)

    def purpose(self, p: str):
        self.query.purpose(p)
        self._purpose = p
        return ExecutableStockItemRequest(self)

    def optimize_for_continuous_page_fetch(self):
        self.query.optimize_for_continuous_page_fetch()
        return self

    def optimize_for_continuous_page_fetch_with(self, namespace: str, ttl_seconds: int):
        self.query.optimize_for_continuous_page_fetch_with(namespace, ttl_seconds)
        return self

    def optimize_pagination_with_id_set(self):
        self.query.optimize_pagination_with_id_set()
        return self

    def optimize_pagination_with_id_set_config(self, namespace: str, ttl_seconds: int, max_ids: int):
        self.query.optimize_pagination_with_id_set_config(namespace, ttl_seconds, max_ids)
        return self

    def top_n_probe_parent_threshold(self, threshold: int):
        self.query.top_n_probe_parent_threshold(threshold)
        return self

    def limit(self, n: int):
        self.query.limit(n)
        return self

    def offset(self, n: int):
        self.query.offset(n)
        return self

    def with_deleted_rows(self):
        self.query.with_deleted_rows()
        return self

    def deleted_rows_only(self):
        self.query.deleted_rows_only()
        return self

    def select_self_fields(self):
        self.query.project(_TeaqlFields.ID_PROPERTY_COLUMN, _TeaqlFields.PRODUCT_CATEGORY_PROPERTY_COLUMN, _TeaqlFields.SKU_CODE_PROPERTY_COLUMN, _TeaqlFields.NAME_PROPERTY_COLUMN, _TeaqlFields.CREATE_TIME_PROPERTY_COLUMN, _TeaqlFields.UPDATE_TIME_PROPERTY_COLUMN, _TeaqlFields.VERSION_PROPERTY_COLUMN)
        return self

    def select_id(self):
        self.query.project(_TeaqlFields.ID_PROPERTY_COLUMN)
        return self


    def select_sku_code(self):
        self.query.project(_TeaqlFields.SKU_CODE_PROPERTY_COLUMN)
        return self

    def select_name(self):
        self.query.project(_TeaqlFields.NAME_PROPERTY_COLUMN)
        return self

    def select_create_time(self):
        self.query.project(_TeaqlFields.CREATE_TIME_PROPERTY_COLUMN)
        return self

    def select_update_time(self):
        self.query.project(_TeaqlFields.UPDATE_TIME_PROPERTY_COLUMN)
        return self

    def select_version(self):
        self.query.project(_TeaqlFields.VERSION_PROPERTY_COLUMN)
        return self

    def select_product_category_with(self, child_request):
        self.query.project(_TeaqlFields.PRODUCT_CATEGORY_PROPERTY_COLUMN)
        self.query.relation_query(_TeaqlFields.PRODUCT_CATEGORY_PROPERTY_COLUMN, child_request.query,
            QueryOperation("relation-select", "select_product_category_with", relation=_TeaqlFields.PRODUCT_CATEGORY_PROPERTY_COLUMN))
        return self
    def with_product_category_matching(self, child_request):
        child_request.query.projection = ["id"]
        self.query.and_filter(in_subquery(column(_TeaqlFields.PRODUCT_CATEGORY_PROPERTY_COLUMN), "ProductCategory", child_request.query))
        return self

    def without_product_category_matching(self, child_request):
        child_request.query.projection = ["id"]
        self.query.and_filter(not_in_subquery(column(_TeaqlFields.PRODUCT_CATEGORY_PROPERTY_COLUMN), "ProductCategory", child_request.query))
        return self

    def have_product_category(self):
        self.query.and_filter(is_not_null(column(_TeaqlFields.PRODUCT_CATEGORY_PROPERTY_COLUMN)))
        return self

    def have_no_product_category(self):
        self.query.and_filter(is_null(column(_TeaqlFields.PRODUCT_CATEGORY_PROPERTY_COLUMN)))
        return self

    def with_id_is(self, val):
        self.query.and_filter(eq(_TeaqlFields.ID_PROPERTY_COLUMN, val))
        return self

    def with_id_is_not(self, val):
        self.query.and_filter(ne(_TeaqlFields.ID_PROPERTY_COLUMN, val))
        return self

    def with_id_in(self, *vals):
        self.query.and_filter(in_list(_TeaqlFields.ID_PROPERTY_COLUMN, list(vals)))
        return self

    def with_id_not_in(self, *vals):
        self.query.and_filter(not_in_list(_TeaqlFields.ID_PROPERTY_COLUMN, list(vals)))
        return self

    def with_id_greater_than(self, val):
        self.query.and_filter(gt(_TeaqlFields.ID_PROPERTY_COLUMN, val))
        return self

    def with_id_greater_than_or_equal_to(self, val):
        self.query.and_filter(gte(_TeaqlFields.ID_PROPERTY_COLUMN, val))
        return self

    def with_id_less_than(self, val):
        self.query.and_filter(lt(_TeaqlFields.ID_PROPERTY_COLUMN, val))
        return self

    def with_id_less_than_or_equal_to(self, val):
        self.query.and_filter(lte(_TeaqlFields.ID_PROPERTY_COLUMN, val))
        return self

    def with_id_between(self, lower, upper):
        self.query.and_filter(between(column(_TeaqlFields.ID_PROPERTY_COLUMN), value(lower), value(upper)))
        return self

    def with_id_is_known(self):
        self.query.and_filter(is_not_null(column(_TeaqlFields.ID_PROPERTY_COLUMN)))
        return self

    def with_id_is_unknown(self):
        self.query.and_filter(is_null(column(_TeaqlFields.ID_PROPERTY_COLUMN)))
        return self

    def filter_by_product_category(self, val):
        self.query.and_filter(eq(_TeaqlFields.PRODUCT_CATEGORY_PROPERTY_COLUMN, val))
        return self

    def with_sku_code_containing(self, val: str):
        self.query.and_filter(contain(_TeaqlFields.SKU_CODE_PROPERTY_COLUMN, val))
        return self

    def with_sku_code_not_containing(self, val: str):
        self.query.and_filter(not_contain(_TeaqlFields.SKU_CODE_PROPERTY_COLUMN, val))
        return self

    def with_sku_code_starting_with(self, val: str):
        self.query.and_filter(begin_with(_TeaqlFields.SKU_CODE_PROPERTY_COLUMN, val))
        return self

    def with_sku_code_not_starting_with(self, val: str):
        self.query.and_filter(not_begin_with(_TeaqlFields.SKU_CODE_PROPERTY_COLUMN, val))
        return self

    def with_sku_code_ending_with(self, val: str):
        self.query.and_filter(end_with(_TeaqlFields.SKU_CODE_PROPERTY_COLUMN, val))
        return self

    def with_sku_code_not_ending_with(self, val: str):
        self.query.and_filter(not_end_with(_TeaqlFields.SKU_CODE_PROPERTY_COLUMN, val))
        return self

    def with_sku_code_sounding_like(self, val: str):
        self.query.and_filter(sound_like(_TeaqlFields.SKU_CODE_PROPERTY_COLUMN, val))
        return self

    def with_sku_code_is(self, val: str):
        self.query.and_filter(eq(_TeaqlFields.SKU_CODE_PROPERTY_COLUMN, val))
        return self
    def with_sku_code_is_not(self, val):
        self.query.and_filter(ne(_TeaqlFields.SKU_CODE_PROPERTY_COLUMN, val))
        return self

    def with_sku_code_in(self, *vals):
        self.query.and_filter(in_list(_TeaqlFields.SKU_CODE_PROPERTY_COLUMN, list(vals)))
        return self

    def with_sku_code_not_in(self, *vals):
        self.query.and_filter(not_in_list(_TeaqlFields.SKU_CODE_PROPERTY_COLUMN, list(vals)))
        return self

    def with_sku_code_greater_than(self, val):
        self.query.and_filter(gt(_TeaqlFields.SKU_CODE_PROPERTY_COLUMN, val))
        return self

    def with_sku_code_greater_than_or_equal_to(self, val):
        self.query.and_filter(gte(_TeaqlFields.SKU_CODE_PROPERTY_COLUMN, val))
        return self

    def with_sku_code_less_than(self, val):
        self.query.and_filter(lt(_TeaqlFields.SKU_CODE_PROPERTY_COLUMN, val))
        return self

    def with_sku_code_less_than_or_equal_to(self, val):
        self.query.and_filter(lte(_TeaqlFields.SKU_CODE_PROPERTY_COLUMN, val))
        return self

    def with_sku_code_between(self, lower, upper):
        self.query.and_filter(between(column(_TeaqlFields.SKU_CODE_PROPERTY_COLUMN), value(lower), value(upper)))
        return self

    def with_sku_code_is_known(self):
        self.query.and_filter(is_not_null(column(_TeaqlFields.SKU_CODE_PROPERTY_COLUMN)))
        return self

    def with_sku_code_is_unknown(self):
        self.query.and_filter(is_null(column(_TeaqlFields.SKU_CODE_PROPERTY_COLUMN)))
        return self

    def with_name_containing(self, val: str):
        self.query.and_filter(contain(_TeaqlFields.NAME_PROPERTY_COLUMN, val))
        return self

    def with_name_not_containing(self, val: str):
        self.query.and_filter(not_contain(_TeaqlFields.NAME_PROPERTY_COLUMN, val))
        return self

    def with_name_starting_with(self, val: str):
        self.query.and_filter(begin_with(_TeaqlFields.NAME_PROPERTY_COLUMN, val))
        return self

    def with_name_not_starting_with(self, val: str):
        self.query.and_filter(not_begin_with(_TeaqlFields.NAME_PROPERTY_COLUMN, val))
        return self

    def with_name_ending_with(self, val: str):
        self.query.and_filter(end_with(_TeaqlFields.NAME_PROPERTY_COLUMN, val))
        return self

    def with_name_not_ending_with(self, val: str):
        self.query.and_filter(not_end_with(_TeaqlFields.NAME_PROPERTY_COLUMN, val))
        return self

    def with_name_sounding_like(self, val: str):
        self.query.and_filter(sound_like(_TeaqlFields.NAME_PROPERTY_COLUMN, val))
        return self

    def with_name_is(self, val: str):
        self.query.and_filter(eq(_TeaqlFields.NAME_PROPERTY_COLUMN, val))
        return self
    def with_name_is_not(self, val):
        self.query.and_filter(ne(_TeaqlFields.NAME_PROPERTY_COLUMN, val))
        return self

    def with_name_in(self, *vals):
        self.query.and_filter(in_list(_TeaqlFields.NAME_PROPERTY_COLUMN, list(vals)))
        return self

    def with_name_not_in(self, *vals):
        self.query.and_filter(not_in_list(_TeaqlFields.NAME_PROPERTY_COLUMN, list(vals)))
        return self

    def with_name_greater_than(self, val):
        self.query.and_filter(gt(_TeaqlFields.NAME_PROPERTY_COLUMN, val))
        return self

    def with_name_greater_than_or_equal_to(self, val):
        self.query.and_filter(gte(_TeaqlFields.NAME_PROPERTY_COLUMN, val))
        return self

    def with_name_less_than(self, val):
        self.query.and_filter(lt(_TeaqlFields.NAME_PROPERTY_COLUMN, val))
        return self

    def with_name_less_than_or_equal_to(self, val):
        self.query.and_filter(lte(_TeaqlFields.NAME_PROPERTY_COLUMN, val))
        return self

    def with_name_between(self, lower, upper):
        self.query.and_filter(between(column(_TeaqlFields.NAME_PROPERTY_COLUMN), value(lower), value(upper)))
        return self

    def with_name_is_known(self):
        self.query.and_filter(is_not_null(column(_TeaqlFields.NAME_PROPERTY_COLUMN)))
        return self

    def with_name_is_unknown(self):
        self.query.and_filter(is_null(column(_TeaqlFields.NAME_PROPERTY_COLUMN)))
        return self

    def with_create_time_is(self, val):
        self.query.and_filter(eq(_TeaqlFields.CREATE_TIME_PROPERTY_COLUMN, val))
        return self

    def with_create_time_is_not(self, val):
        self.query.and_filter(ne(_TeaqlFields.CREATE_TIME_PROPERTY_COLUMN, val))
        return self

    def with_create_time_in(self, *vals):
        self.query.and_filter(in_list(_TeaqlFields.CREATE_TIME_PROPERTY_COLUMN, list(vals)))
        return self

    def with_create_time_not_in(self, *vals):
        self.query.and_filter(not_in_list(_TeaqlFields.CREATE_TIME_PROPERTY_COLUMN, list(vals)))
        return self

    def with_create_time_greater_than(self, val):
        self.query.and_filter(gt(_TeaqlFields.CREATE_TIME_PROPERTY_COLUMN, val))
        return self

    def with_create_time_greater_than_or_equal_to(self, val):
        self.query.and_filter(gte(_TeaqlFields.CREATE_TIME_PROPERTY_COLUMN, val))
        return self

    def with_create_time_less_than(self, val):
        self.query.and_filter(lt(_TeaqlFields.CREATE_TIME_PROPERTY_COLUMN, val))
        return self

    def with_create_time_less_than_or_equal_to(self, val):
        self.query.and_filter(lte(_TeaqlFields.CREATE_TIME_PROPERTY_COLUMN, val))
        return self

    def with_create_time_between(self, lower, upper):
        self.query.and_filter(between(column(_TeaqlFields.CREATE_TIME_PROPERTY_COLUMN), value(lower), value(upper)))
        return self

    def with_create_time_is_known(self):
        self.query.and_filter(is_not_null(column(_TeaqlFields.CREATE_TIME_PROPERTY_COLUMN)))
        return self

    def with_create_time_is_unknown(self):
        self.query.and_filter(is_null(column(_TeaqlFields.CREATE_TIME_PROPERTY_COLUMN)))
        return self

    def with_update_time_is(self, val):
        self.query.and_filter(eq(_TeaqlFields.UPDATE_TIME_PROPERTY_COLUMN, val))
        return self

    def with_update_time_is_not(self, val):
        self.query.and_filter(ne(_TeaqlFields.UPDATE_TIME_PROPERTY_COLUMN, val))
        return self

    def with_update_time_in(self, *vals):
        self.query.and_filter(in_list(_TeaqlFields.UPDATE_TIME_PROPERTY_COLUMN, list(vals)))
        return self

    def with_update_time_not_in(self, *vals):
        self.query.and_filter(not_in_list(_TeaqlFields.UPDATE_TIME_PROPERTY_COLUMN, list(vals)))
        return self

    def with_update_time_greater_than(self, val):
        self.query.and_filter(gt(_TeaqlFields.UPDATE_TIME_PROPERTY_COLUMN, val))
        return self

    def with_update_time_greater_than_or_equal_to(self, val):
        self.query.and_filter(gte(_TeaqlFields.UPDATE_TIME_PROPERTY_COLUMN, val))
        return self

    def with_update_time_less_than(self, val):
        self.query.and_filter(lt(_TeaqlFields.UPDATE_TIME_PROPERTY_COLUMN, val))
        return self

    def with_update_time_less_than_or_equal_to(self, val):
        self.query.and_filter(lte(_TeaqlFields.UPDATE_TIME_PROPERTY_COLUMN, val))
        return self

    def with_update_time_between(self, lower, upper):
        self.query.and_filter(between(column(_TeaqlFields.UPDATE_TIME_PROPERTY_COLUMN), value(lower), value(upper)))
        return self

    def with_update_time_is_known(self):
        self.query.and_filter(is_not_null(column(_TeaqlFields.UPDATE_TIME_PROPERTY_COLUMN)))
        return self

    def with_update_time_is_unknown(self):
        self.query.and_filter(is_null(column(_TeaqlFields.UPDATE_TIME_PROPERTY_COLUMN)))
        return self

    def with_version_is(self, val):
        self.query.and_filter(eq(_TeaqlFields.VERSION_PROPERTY_COLUMN, val))
        return self

    def with_version_is_not(self, val):
        self.query.and_filter(ne(_TeaqlFields.VERSION_PROPERTY_COLUMN, val))
        return self

    def with_version_in(self, *vals):
        self.query.and_filter(in_list(_TeaqlFields.VERSION_PROPERTY_COLUMN, list(vals)))
        return self

    def with_version_not_in(self, *vals):
        self.query.and_filter(not_in_list(_TeaqlFields.VERSION_PROPERTY_COLUMN, list(vals)))
        return self

    def with_version_greater_than(self, val):
        self.query.and_filter(gt(_TeaqlFields.VERSION_PROPERTY_COLUMN, val))
        return self

    def with_version_greater_than_or_equal_to(self, val):
        self.query.and_filter(gte(_TeaqlFields.VERSION_PROPERTY_COLUMN, val))
        return self

    def with_version_less_than(self, val):
        self.query.and_filter(lt(_TeaqlFields.VERSION_PROPERTY_COLUMN, val))
        return self

    def with_version_less_than_or_equal_to(self, val):
        self.query.and_filter(lte(_TeaqlFields.VERSION_PROPERTY_COLUMN, val))
        return self

    def with_version_between(self, lower, upper):
        self.query.and_filter(between(column(_TeaqlFields.VERSION_PROPERTY_COLUMN), value(lower), value(upper)))
        return self

    def with_version_is_known(self):
        self.query.and_filter(is_not_null(column(_TeaqlFields.VERSION_PROPERTY_COLUMN)))
        return self

    def with_version_is_unknown(self):
        self.query.and_filter(is_null(column(_TeaqlFields.VERSION_PROPERTY_COLUMN)))
        return self

    def order_by_id_ascending(self):
        self.query.order_by(_TeaqlFields.ID_PROPERTY_COLUMN, "asc")
        return self

    def order_by_id_descending(self):
        self.query.order_by(_TeaqlFields.ID_PROPERTY_COLUMN, "desc")
        return self


    def order_by_sku_code_ascending(self):
        self.query.order_by(_TeaqlFields.SKU_CODE_PROPERTY_COLUMN, "asc")
        return self

    def order_by_sku_code_descending(self):
        self.query.order_by(_TeaqlFields.SKU_CODE_PROPERTY_COLUMN, "desc")
        return self

    def order_by_name_ascending(self):
        self.query.order_by(_TeaqlFields.NAME_PROPERTY_COLUMN, "asc")
        return self

    def order_by_name_descending(self):
        self.query.order_by(_TeaqlFields.NAME_PROPERTY_COLUMN, "desc")
        return self

    def order_by_create_time_ascending(self):
        self.query.order_by(_TeaqlFields.CREATE_TIME_PROPERTY_COLUMN, "asc")
        return self

    def order_by_create_time_descending(self):
        self.query.order_by(_TeaqlFields.CREATE_TIME_PROPERTY_COLUMN, "desc")
        return self

    def order_by_update_time_ascending(self):
        self.query.order_by(_TeaqlFields.UPDATE_TIME_PROPERTY_COLUMN, "asc")
        return self

    def order_by_update_time_descending(self):
        self.query.order_by(_TeaqlFields.UPDATE_TIME_PROPERTY_COLUMN, "desc")
        return self

    def order_by_version_ascending(self):
        self.query.order_by(_TeaqlFields.VERSION_PROPERTY_COLUMN, "asc")
        return self

    def order_by_version_descending(self):
        self.query.order_by(_TeaqlFields.VERSION_PROPERTY_COLUMN, "desc")
        return self


    def count(self):
        self.query.count_field("id", "count")
        self._page_count_alias = "count"
        self._page_count_method = "count"
        return self

    def count_as(self, ret_name: str):
        self.query.count_field("id", ret_name)
        self._page_count_alias = ret_name
        self._page_count_method = "count_as"
        return self

    def group_by_id(self):
        self.query.group_by(_TeaqlFields.ID_PROPERTY_COLUMN)
        return self

    def group_by_id_as(self, ret_name: str):
        self.query.group_by(_TeaqlFields.ID_PROPERTY_COLUMN)
        self.query.project_expr(ret_name, column(_TeaqlFields.ID_PROPERTY_COLUMN))
        return self
    def group_by_product_category(self):
        self.query.group_by(_TeaqlFields.PRODUCT_CATEGORY_PROPERTY_COLUMN)
        return self

    def group_by_product_category_as(self, ret_name: str):
        self.query.group_by(_TeaqlFields.PRODUCT_CATEGORY_PROPERTY_COLUMN)
        self.query.project_expr(ret_name, column(_TeaqlFields.PRODUCT_CATEGORY_PROPERTY_COLUMN))
        return self
    def group_by_sku_code(self):
        self.query.group_by(_TeaqlFields.SKU_CODE_PROPERTY_COLUMN)
        return self

    def group_by_sku_code_as(self, ret_name: str):
        self.query.group_by(_TeaqlFields.SKU_CODE_PROPERTY_COLUMN)
        self.query.project_expr(ret_name, column(_TeaqlFields.SKU_CODE_PROPERTY_COLUMN))
        return self
    def group_by_name(self):
        self.query.group_by(_TeaqlFields.NAME_PROPERTY_COLUMN)
        return self

    def group_by_name_as(self, ret_name: str):
        self.query.group_by(_TeaqlFields.NAME_PROPERTY_COLUMN)
        self.query.project_expr(ret_name, column(_TeaqlFields.NAME_PROPERTY_COLUMN))
        return self
    def group_by_create_time(self):
        self.query.group_by(_TeaqlFields.CREATE_TIME_PROPERTY_COLUMN)
        return self

    def group_by_create_time_as(self, ret_name: str):
        self.query.group_by(_TeaqlFields.CREATE_TIME_PROPERTY_COLUMN)
        self.query.project_expr(ret_name, column(_TeaqlFields.CREATE_TIME_PROPERTY_COLUMN))
        return self
    def group_by_update_time(self):
        self.query.group_by(_TeaqlFields.UPDATE_TIME_PROPERTY_COLUMN)
        return self

    def group_by_update_time_as(self, ret_name: str):
        self.query.group_by(_TeaqlFields.UPDATE_TIME_PROPERTY_COLUMN)
        self.query.project_expr(ret_name, column(_TeaqlFields.UPDATE_TIME_PROPERTY_COLUMN))
        return self
    def group_by_version(self):
        self.query.group_by(_TeaqlFields.VERSION_PROPERTY_COLUMN)
        return self

    def group_by_version_as(self, ret_name: str):
        self.query.group_by(_TeaqlFields.VERSION_PROPERTY_COLUMN)
        self.query.project_expr(ret_name, column(_TeaqlFields.VERSION_PROPERTY_COLUMN))
        return self
    def select_sales_line_list(self):
        from requests.sales_line_request import SalesLineRequest
        return self.select_sales_line_list_with(SalesLineRequest())

    def select_sales_line_list_with(self, child_request):
        self.query.relation_query("sales_line_list", child_request.query,
            QueryOperation("relation-select", "select_sales_line_list_with", relation="sales_line_list"))
        return self
    def have_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.with_sales_line_list_matching(SalesLineRequest())

    def have_no_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.without_sales_line_list_matching(SalesLineRequest())

    def with_sales_line_list_matching(self, child_request):
        child_request.query.projection = ["stock_item"]
        self.query.and_filter(in_subquery(column("id"), "SalesLine", child_request.query))
        return self

    def without_sales_line_list_matching(self, child_request):
        child_request.query.projection = ["stock_item"]
        self.query.and_filter(not_in_subquery(column("id"), "SalesLine", child_request.query))
        return self
    def count_sales_lines(self):
        return self.count_sales_lines_as("count_sales_lines")

    def count_sales_lines_as(self, alias: str):
        from requests.sales_line_request import SalesLineRequest
        self.count_sales_lines_with(alias, SalesLineRequest())
        self.query.relation_aggregates[-1].operation = QueryOperation(
            "relation-count", "count_sales_lines_as", alias, "sales_line_list")
        return self

    def count_sales_lines_with(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.count_field("id", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("relation-count", "count_sales_lines_with", alias, "sales_line_list"))
        )
        return self

    def min_quantity_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.min_quantity_of_sales_lines_as(
            "min_quantity_of_sales_lines", SalesLineRequest())

    def min_quantity_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.min("quantity", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "min_quantity_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def max_quantity_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.max_quantity_of_sales_lines_as(
            "max_quantity_of_sales_lines", SalesLineRequest())

    def max_quantity_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.max("quantity", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "max_quantity_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def sum_quantity_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.sum_quantity_of_sales_lines_as(
            "sum_quantity_of_sales_lines", SalesLineRequest())

    def sum_quantity_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sum("quantity", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "sum_quantity_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def avg_quantity_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.avg_quantity_of_sales_lines_as(
            "avg_quantity_of_sales_lines", SalesLineRequest())

    def avg_quantity_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.avg("quantity", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "avg_quantity_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def standardDeviation_quantity_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.standardDeviation_quantity_of_sales_lines_as(
            "standardDeviation_quantity_of_sales_lines", SalesLineRequest())

    def standardDeviation_quantity_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.standardDeviation("quantity", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "standardDeviation_quantity_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def squareRootOfPopulationStandardDeviation_quantity_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.squareRootOfPopulationStandardDeviation_quantity_of_sales_lines_as(
            "squareRootOfPopulationStandardDeviation_quantity_of_sales_lines", SalesLineRequest())

    def squareRootOfPopulationStandardDeviation_quantity_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.squareRootOfPopulationStandardDeviation("quantity", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "squareRootOfPopulationStandardDeviation_quantity_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def sampleVariance_quantity_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.sampleVariance_quantity_of_sales_lines_as(
            "sampleVariance_quantity_of_sales_lines", SalesLineRequest())

    def sampleVariance_quantity_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sampleVariance("quantity", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "sampleVariance_quantity_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def samplePopulationVariance_quantity_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.samplePopulationVariance_quantity_of_sales_lines_as(
            "samplePopulationVariance_quantity_of_sales_lines", SalesLineRequest())

    def samplePopulationVariance_quantity_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.samplePopulationVariance("quantity", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "samplePopulationVariance_quantity_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def min_unit_price_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.min_unit_price_minor_of_sales_lines_as(
            "min_unit_price_minor_of_sales_lines", SalesLineRequest())

    def min_unit_price_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.min("unit_price_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "min_unit_price_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def max_unit_price_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.max_unit_price_minor_of_sales_lines_as(
            "max_unit_price_minor_of_sales_lines", SalesLineRequest())

    def max_unit_price_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.max("unit_price_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "max_unit_price_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def sum_unit_price_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.sum_unit_price_minor_of_sales_lines_as(
            "sum_unit_price_minor_of_sales_lines", SalesLineRequest())

    def sum_unit_price_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sum("unit_price_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "sum_unit_price_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def avg_unit_price_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.avg_unit_price_minor_of_sales_lines_as(
            "avg_unit_price_minor_of_sales_lines", SalesLineRequest())

    def avg_unit_price_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.avg("unit_price_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "avg_unit_price_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def standardDeviation_unit_price_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.standardDeviation_unit_price_minor_of_sales_lines_as(
            "standardDeviation_unit_price_minor_of_sales_lines", SalesLineRequest())

    def standardDeviation_unit_price_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.standardDeviation("unit_price_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "standardDeviation_unit_price_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def squareRootOfPopulationStandardDeviation_unit_price_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.squareRootOfPopulationStandardDeviation_unit_price_minor_of_sales_lines_as(
            "squareRootOfPopulationStandardDeviation_unit_price_minor_of_sales_lines", SalesLineRequest())

    def squareRootOfPopulationStandardDeviation_unit_price_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.squareRootOfPopulationStandardDeviation("unit_price_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "squareRootOfPopulationStandardDeviation_unit_price_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def sampleVariance_unit_price_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.sampleVariance_unit_price_minor_of_sales_lines_as(
            "sampleVariance_unit_price_minor_of_sales_lines", SalesLineRequest())

    def sampleVariance_unit_price_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sampleVariance("unit_price_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "sampleVariance_unit_price_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def samplePopulationVariance_unit_price_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.samplePopulationVariance_unit_price_minor_of_sales_lines_as(
            "samplePopulationVariance_unit_price_minor_of_sales_lines", SalesLineRequest())

    def samplePopulationVariance_unit_price_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.samplePopulationVariance("unit_price_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "samplePopulationVariance_unit_price_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def min_discount_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.min_discount_minor_of_sales_lines_as(
            "min_discount_minor_of_sales_lines", SalesLineRequest())

    def min_discount_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.min("discount_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "min_discount_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def max_discount_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.max_discount_minor_of_sales_lines_as(
            "max_discount_minor_of_sales_lines", SalesLineRequest())

    def max_discount_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.max("discount_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "max_discount_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def sum_discount_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.sum_discount_minor_of_sales_lines_as(
            "sum_discount_minor_of_sales_lines", SalesLineRequest())

    def sum_discount_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sum("discount_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "sum_discount_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def avg_discount_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.avg_discount_minor_of_sales_lines_as(
            "avg_discount_minor_of_sales_lines", SalesLineRequest())

    def avg_discount_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.avg("discount_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "avg_discount_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def standardDeviation_discount_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.standardDeviation_discount_minor_of_sales_lines_as(
            "standardDeviation_discount_minor_of_sales_lines", SalesLineRequest())

    def standardDeviation_discount_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.standardDeviation("discount_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "standardDeviation_discount_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def squareRootOfPopulationStandardDeviation_discount_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.squareRootOfPopulationStandardDeviation_discount_minor_of_sales_lines_as(
            "squareRootOfPopulationStandardDeviation_discount_minor_of_sales_lines", SalesLineRequest())

    def squareRootOfPopulationStandardDeviation_discount_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.squareRootOfPopulationStandardDeviation("discount_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "squareRootOfPopulationStandardDeviation_discount_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def sampleVariance_discount_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.sampleVariance_discount_minor_of_sales_lines_as(
            "sampleVariance_discount_minor_of_sales_lines", SalesLineRequest())

    def sampleVariance_discount_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sampleVariance("discount_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "sampleVariance_discount_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def samplePopulationVariance_discount_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.samplePopulationVariance_discount_minor_of_sales_lines_as(
            "samplePopulationVariance_discount_minor_of_sales_lines", SalesLineRequest())

    def samplePopulationVariance_discount_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.samplePopulationVariance("discount_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "samplePopulationVariance_discount_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def min_line_amount_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.min_line_amount_minor_of_sales_lines_as(
            "min_line_amount_minor_of_sales_lines", SalesLineRequest())

    def min_line_amount_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.min("line_amount_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "min_line_amount_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def max_line_amount_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.max_line_amount_minor_of_sales_lines_as(
            "max_line_amount_minor_of_sales_lines", SalesLineRequest())

    def max_line_amount_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.max("line_amount_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "max_line_amount_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def sum_line_amount_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.sum_line_amount_minor_of_sales_lines_as(
            "sum_line_amount_minor_of_sales_lines", SalesLineRequest())

    def sum_line_amount_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sum("line_amount_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "sum_line_amount_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def avg_line_amount_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.avg_line_amount_minor_of_sales_lines_as(
            "avg_line_amount_minor_of_sales_lines", SalesLineRequest())

    def avg_line_amount_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.avg("line_amount_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "avg_line_amount_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def standardDeviation_line_amount_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.standardDeviation_line_amount_minor_of_sales_lines_as(
            "standardDeviation_line_amount_minor_of_sales_lines", SalesLineRequest())

    def standardDeviation_line_amount_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.standardDeviation("line_amount_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "standardDeviation_line_amount_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def squareRootOfPopulationStandardDeviation_line_amount_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.squareRootOfPopulationStandardDeviation_line_amount_minor_of_sales_lines_as(
            "squareRootOfPopulationStandardDeviation_line_amount_minor_of_sales_lines", SalesLineRequest())

    def squareRootOfPopulationStandardDeviation_line_amount_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.squareRootOfPopulationStandardDeviation("line_amount_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "squareRootOfPopulationStandardDeviation_line_amount_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def sampleVariance_line_amount_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.sampleVariance_line_amount_minor_of_sales_lines_as(
            "sampleVariance_line_amount_minor_of_sales_lines", SalesLineRequest())

    def sampleVariance_line_amount_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sampleVariance("line_amount_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "sampleVariance_line_amount_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def samplePopulationVariance_line_amount_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.samplePopulationVariance_line_amount_minor_of_sales_lines_as(
            "samplePopulationVariance_line_amount_minor_of_sales_lines", SalesLineRequest())

    def samplePopulationVariance_line_amount_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.samplePopulationVariance("line_amount_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "samplePopulationVariance_line_amount_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def min_unit_cost_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.min_unit_cost_minor_of_sales_lines_as(
            "min_unit_cost_minor_of_sales_lines", SalesLineRequest())

    def min_unit_cost_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.min("unit_cost_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "min_unit_cost_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def max_unit_cost_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.max_unit_cost_minor_of_sales_lines_as(
            "max_unit_cost_minor_of_sales_lines", SalesLineRequest())

    def max_unit_cost_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.max("unit_cost_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "max_unit_cost_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def sum_unit_cost_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.sum_unit_cost_minor_of_sales_lines_as(
            "sum_unit_cost_minor_of_sales_lines", SalesLineRequest())

    def sum_unit_cost_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sum("unit_cost_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "sum_unit_cost_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def avg_unit_cost_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.avg_unit_cost_minor_of_sales_lines_as(
            "avg_unit_cost_minor_of_sales_lines", SalesLineRequest())

    def avg_unit_cost_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.avg("unit_cost_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "avg_unit_cost_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def standardDeviation_unit_cost_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.standardDeviation_unit_cost_minor_of_sales_lines_as(
            "standardDeviation_unit_cost_minor_of_sales_lines", SalesLineRequest())

    def standardDeviation_unit_cost_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.standardDeviation("unit_cost_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "standardDeviation_unit_cost_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def squareRootOfPopulationStandardDeviation_unit_cost_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.squareRootOfPopulationStandardDeviation_unit_cost_minor_of_sales_lines_as(
            "squareRootOfPopulationStandardDeviation_unit_cost_minor_of_sales_lines", SalesLineRequest())

    def squareRootOfPopulationStandardDeviation_unit_cost_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.squareRootOfPopulationStandardDeviation("unit_cost_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "squareRootOfPopulationStandardDeviation_unit_cost_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def sampleVariance_unit_cost_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.sampleVariance_unit_cost_minor_of_sales_lines_as(
            "sampleVariance_unit_cost_minor_of_sales_lines", SalesLineRequest())

    def sampleVariance_unit_cost_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sampleVariance("unit_cost_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "sampleVariance_unit_cost_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def samplePopulationVariance_unit_cost_minor_of_sales_lines(self):
        from requests.sales_line_request import SalesLineRequest
        return self.samplePopulationVariance_unit_cost_minor_of_sales_lines_as(
            "samplePopulationVariance_unit_cost_minor_of_sales_lines", SalesLineRequest())

    def samplePopulationVariance_unit_cost_minor_of_sales_lines_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.samplePopulationVariance("unit_cost_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_line_list", alias, query, True,
                QueryOperation("aggregate", "samplePopulationVariance_unit_cost_minor_of_sales_lines_as", alias, "sales_line_list"))
        )
        return self
    def stats_from_sales_lines(self, child_request: "SalesLineRequest"):
        return self.stats_from_sales_lines_as("refinements", child_request)

    def stats_from_sales_lines_as(self, alias: str, child_request: "SalesLineRequest", single_result: bool = False):
        from requests.sales_line_request import SalesLineRequest
        if not isinstance(child_request, SalesLineRequest):
            raise TypeError("Expected SalesLineRequest for sales_line_list")
        if not hasattr(self.query, "stats_from"):
            raise RuntimeError("Grouped statistics require a runtime with SelectQuery.stats_from")
        self.query.stats_from("sales_line_list", alias, child_request.query, single_result,
            QueryOperation("aggregate", "stats_from_sales_lines_as", alias, "sales_line_list"))
        return self
    def facet_by_product_category_as(self, name: str, request: QuerySelection,
                                      include_all_facets: bool = True):
        self.query.facet_by(name, _TeaqlFields.PRODUCT_CATEGORY_PROPERTY_COLUMN, request.query, include_all_facets,
            QueryOperation("facet", "facet_by_product_category_as", name, _TeaqlFields.PRODUCT_CATEGORY_PROPERTY_COLUMN))
        return self


class ExecutableStockItemRequest:
    def __init__(self, request):
        self._request = request

    def comment(self, c: str):
        self._request.comment(c)
        return self

    async def new_entity(self, context) -> StockItem:
        request = self._request
        QueryIntent(request._comment, request._purpose)
        identity = await context.next_id("StockItem")
        entity = context.initialize_entity("StockItem", StockItem._teaql_from_reserved_id(identity))
        if not isinstance(entity, StockItem):
            raise TypeError("entity initializer returned an incompatible StockItem")
        return entity

    async def execute_for_result(self, context):
        self = self._request
        req = QueryRequest(self.query, _comment=self._comment, _purpose=self._purpose)
        req = context.prepare_query_request(req)
        service = context.require_resource("dataService")
        return await service.query(context, req)

    async def execute_for_rows(self, context):
        return (await self.execute_for_result(context)).rows

    async def execute_for_list(self, context) -> SmartList[StockItem]:
        from teaql.runtime.query_list import execute_typed_list
        request = self._request
        QueryIntent(request._comment, request._purpose)
        query = deepcopy(request.query)
        authorized = context.prepare_query(query)
        root = QueryRequest(authorized, _comment=request._comment, _purpose=request._purpose)
        operation = (QueryOperation("named-count", request._page_count_method or "count",
            request._page_count_alias if request._page_count_method == "count_as" else None)
            if request._page_count_alias is not None else None)
        return await execute_typed_list(context, root,
            lambda row: StockItem._teaql_from_record(_entity_root=EntityRoot(), **row),
            count_operation=operation, count_alias=request._page_count_alias)

    async def execute_for_one(self, context):
        request = deepcopy(self._request)
        request.limit(1)
        entities = await ExecutableStockItemRequest(request).execute_for_list(context)
        return entities[0] if entities else None

    def execute_for_stream(self, context, chunk_size: int = 1000):
        """Yield entity chunks lazily from the provider cursor."""
        request = deepcopy(self._request)
        QueryIntent(request._comment, request._purpose)
        service = context.require_resource("dataService")
        if not hasattr(service, "query_stream"):
            raise RuntimeError("dataService does not implement query_stream")
        root = QueryRequest(context.prepare_query(request.query), _comment=request._comment, _purpose=request._purpose)
        if root.query.aggregates or root.query.group_by_items or root.query.object_group_bys:
            raise ValueError("Entity streams require entity rows; use a record or aggregation query")
        from teaql.runtime.query_stream import execute_typed_stream
        return execute_typed_stream(context, root,
            lambda row: StockItem._teaql_from_record(_entity_root=EntityRoot(), **row), chunk_size)
