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
from models.sales_line import _TeaqlFields, SalesLine
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from requests.return_credit_request import ReturnCreditRequest

class QuerySelection(Protocol):
    query: SelectQuery

class SalesLineRequest:
    def __init__(self, minimal=False):
        self.query = SelectQuery("SalesLine")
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
        return ExecutableSalesLineRequest(self)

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
        self.query.project(_TeaqlFields.ID_PROPERTY_COLUMN, _TeaqlFields.SALES_ORDER_PROPERTY_COLUMN, _TeaqlFields.STOCK_ITEM_PROPERTY_COLUMN, _TeaqlFields.QUANTITY_PROPERTY_COLUMN, _TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN, _TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN, _TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN, _TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN, _TeaqlFields.CREATE_TIME_PROPERTY_COLUMN, _TeaqlFields.UPDATE_TIME_PROPERTY_COLUMN, _TeaqlFields.VERSION_PROPERTY_COLUMN)
        return self

    def select_id(self):
        self.query.project(_TeaqlFields.ID_PROPERTY_COLUMN)
        return self



    def select_quantity(self):
        self.query.project(_TeaqlFields.QUANTITY_PROPERTY_COLUMN)
        return self

    def select_unit_price_minor(self):
        self.query.project(_TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN)
        return self

    def select_discount_minor(self):
        self.query.project(_TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN)
        return self

    def select_line_amount_minor(self):
        self.query.project(_TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN)
        return self

    def select_unit_cost_minor(self):
        self.query.project(_TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN)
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

    def select_sales_order_with(self, child_request):
        self.query.project(_TeaqlFields.SALES_ORDER_PROPERTY_COLUMN)
        self.query.relation_query(_TeaqlFields.SALES_ORDER_PROPERTY_COLUMN, child_request.query,
            QueryOperation("relation-select", "select_sales_order_with", relation=_TeaqlFields.SALES_ORDER_PROPERTY_COLUMN))
        return self
    def select_stock_item_with(self, child_request):
        self.query.project(_TeaqlFields.STOCK_ITEM_PROPERTY_COLUMN)
        self.query.relation_query(_TeaqlFields.STOCK_ITEM_PROPERTY_COLUMN, child_request.query,
            QueryOperation("relation-select", "select_stock_item_with", relation=_TeaqlFields.STOCK_ITEM_PROPERTY_COLUMN))
        return self
    def with_sales_order_matching(self, child_request):
        child_request.query.projection = ["id"]
        self.query.and_filter(in_subquery(column(_TeaqlFields.SALES_ORDER_PROPERTY_COLUMN), "SalesOrder", child_request.query))
        return self

    def without_sales_order_matching(self, child_request):
        child_request.query.projection = ["id"]
        self.query.and_filter(not_in_subquery(column(_TeaqlFields.SALES_ORDER_PROPERTY_COLUMN), "SalesOrder", child_request.query))
        return self

    def have_sales_order(self):
        self.query.and_filter(is_not_null(column(_TeaqlFields.SALES_ORDER_PROPERTY_COLUMN)))
        return self

    def have_no_sales_order(self):
        self.query.and_filter(is_null(column(_TeaqlFields.SALES_ORDER_PROPERTY_COLUMN)))
        return self
    def with_stock_item_matching(self, child_request):
        child_request.query.projection = ["id"]
        self.query.and_filter(in_subquery(column(_TeaqlFields.STOCK_ITEM_PROPERTY_COLUMN), "StockItem", child_request.query))
        return self

    def without_stock_item_matching(self, child_request):
        child_request.query.projection = ["id"]
        self.query.and_filter(not_in_subquery(column(_TeaqlFields.STOCK_ITEM_PROPERTY_COLUMN), "StockItem", child_request.query))
        return self

    def have_stock_item(self):
        self.query.and_filter(is_not_null(column(_TeaqlFields.STOCK_ITEM_PROPERTY_COLUMN)))
        return self

    def have_no_stock_item(self):
        self.query.and_filter(is_null(column(_TeaqlFields.STOCK_ITEM_PROPERTY_COLUMN)))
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

    def filter_by_sales_order(self, val):
        self.query.and_filter(eq(_TeaqlFields.SALES_ORDER_PROPERTY_COLUMN, val))
        return self

    def filter_by_stock_item(self, val):
        self.query.and_filter(eq(_TeaqlFields.STOCK_ITEM_PROPERTY_COLUMN, val))
        return self

    def with_quantity_is(self, val):
        self.query.and_filter(eq(_TeaqlFields.QUANTITY_PROPERTY_COLUMN, val))
        return self

    def with_quantity_is_not(self, val):
        self.query.and_filter(ne(_TeaqlFields.QUANTITY_PROPERTY_COLUMN, val))
        return self

    def with_quantity_in(self, *vals):
        self.query.and_filter(in_list(_TeaqlFields.QUANTITY_PROPERTY_COLUMN, list(vals)))
        return self

    def with_quantity_not_in(self, *vals):
        self.query.and_filter(not_in_list(_TeaqlFields.QUANTITY_PROPERTY_COLUMN, list(vals)))
        return self

    def with_quantity_greater_than(self, val):
        self.query.and_filter(gt(_TeaqlFields.QUANTITY_PROPERTY_COLUMN, val))
        return self

    def with_quantity_greater_than_or_equal_to(self, val):
        self.query.and_filter(gte(_TeaqlFields.QUANTITY_PROPERTY_COLUMN, val))
        return self

    def with_quantity_less_than(self, val):
        self.query.and_filter(lt(_TeaqlFields.QUANTITY_PROPERTY_COLUMN, val))
        return self

    def with_quantity_less_than_or_equal_to(self, val):
        self.query.and_filter(lte(_TeaqlFields.QUANTITY_PROPERTY_COLUMN, val))
        return self

    def with_quantity_between(self, lower, upper):
        self.query.and_filter(between(column(_TeaqlFields.QUANTITY_PROPERTY_COLUMN), value(lower), value(upper)))
        return self

    def with_quantity_is_known(self):
        self.query.and_filter(is_not_null(column(_TeaqlFields.QUANTITY_PROPERTY_COLUMN)))
        return self

    def with_quantity_is_unknown(self):
        self.query.and_filter(is_null(column(_TeaqlFields.QUANTITY_PROPERTY_COLUMN)))
        return self

    def with_unit_price_minor_is(self, val):
        self.query.and_filter(eq(_TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_unit_price_minor_is_not(self, val):
        self.query.and_filter(ne(_TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_unit_price_minor_in(self, *vals):
        self.query.and_filter(in_list(_TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN, list(vals)))
        return self

    def with_unit_price_minor_not_in(self, *vals):
        self.query.and_filter(not_in_list(_TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN, list(vals)))
        return self

    def with_unit_price_minor_greater_than(self, val):
        self.query.and_filter(gt(_TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_unit_price_minor_greater_than_or_equal_to(self, val):
        self.query.and_filter(gte(_TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_unit_price_minor_less_than(self, val):
        self.query.and_filter(lt(_TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_unit_price_minor_less_than_or_equal_to(self, val):
        self.query.and_filter(lte(_TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_unit_price_minor_between(self, lower, upper):
        self.query.and_filter(between(column(_TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN), value(lower), value(upper)))
        return self

    def with_unit_price_minor_is_known(self):
        self.query.and_filter(is_not_null(column(_TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN)))
        return self

    def with_unit_price_minor_is_unknown(self):
        self.query.and_filter(is_null(column(_TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN)))
        return self

    def with_discount_minor_is(self, val):
        self.query.and_filter(eq(_TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_discount_minor_is_not(self, val):
        self.query.and_filter(ne(_TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_discount_minor_in(self, *vals):
        self.query.and_filter(in_list(_TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN, list(vals)))
        return self

    def with_discount_minor_not_in(self, *vals):
        self.query.and_filter(not_in_list(_TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN, list(vals)))
        return self

    def with_discount_minor_greater_than(self, val):
        self.query.and_filter(gt(_TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_discount_minor_greater_than_or_equal_to(self, val):
        self.query.and_filter(gte(_TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_discount_minor_less_than(self, val):
        self.query.and_filter(lt(_TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_discount_minor_less_than_or_equal_to(self, val):
        self.query.and_filter(lte(_TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_discount_minor_between(self, lower, upper):
        self.query.and_filter(between(column(_TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN), value(lower), value(upper)))
        return self

    def with_discount_minor_is_known(self):
        self.query.and_filter(is_not_null(column(_TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN)))
        return self

    def with_discount_minor_is_unknown(self):
        self.query.and_filter(is_null(column(_TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN)))
        return self

    def with_line_amount_minor_is(self, val):
        self.query.and_filter(eq(_TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_line_amount_minor_is_not(self, val):
        self.query.and_filter(ne(_TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_line_amount_minor_in(self, *vals):
        self.query.and_filter(in_list(_TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN, list(vals)))
        return self

    def with_line_amount_minor_not_in(self, *vals):
        self.query.and_filter(not_in_list(_TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN, list(vals)))
        return self

    def with_line_amount_minor_greater_than(self, val):
        self.query.and_filter(gt(_TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_line_amount_minor_greater_than_or_equal_to(self, val):
        self.query.and_filter(gte(_TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_line_amount_minor_less_than(self, val):
        self.query.and_filter(lt(_TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_line_amount_minor_less_than_or_equal_to(self, val):
        self.query.and_filter(lte(_TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_line_amount_minor_between(self, lower, upper):
        self.query.and_filter(between(column(_TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN), value(lower), value(upper)))
        return self

    def with_line_amount_minor_is_known(self):
        self.query.and_filter(is_not_null(column(_TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN)))
        return self

    def with_line_amount_minor_is_unknown(self):
        self.query.and_filter(is_null(column(_TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN)))
        return self

    def with_unit_cost_minor_is(self, val):
        self.query.and_filter(eq(_TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_unit_cost_minor_is_not(self, val):
        self.query.and_filter(ne(_TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_unit_cost_minor_in(self, *vals):
        self.query.and_filter(in_list(_TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN, list(vals)))
        return self

    def with_unit_cost_minor_not_in(self, *vals):
        self.query.and_filter(not_in_list(_TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN, list(vals)))
        return self

    def with_unit_cost_minor_greater_than(self, val):
        self.query.and_filter(gt(_TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_unit_cost_minor_greater_than_or_equal_to(self, val):
        self.query.and_filter(gte(_TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_unit_cost_minor_less_than(self, val):
        self.query.and_filter(lt(_TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_unit_cost_minor_less_than_or_equal_to(self, val):
        self.query.and_filter(lte(_TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_unit_cost_minor_between(self, lower, upper):
        self.query.and_filter(between(column(_TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN), value(lower), value(upper)))
        return self

    def with_unit_cost_minor_is_known(self):
        self.query.and_filter(is_not_null(column(_TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN)))
        return self

    def with_unit_cost_minor_is_unknown(self):
        self.query.and_filter(is_null(column(_TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN)))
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



    def order_by_quantity_ascending(self):
        self.query.order_by(_TeaqlFields.QUANTITY_PROPERTY_COLUMN, "asc")
        return self

    def order_by_quantity_descending(self):
        self.query.order_by(_TeaqlFields.QUANTITY_PROPERTY_COLUMN, "desc")
        return self

    def order_by_unit_price_minor_ascending(self):
        self.query.order_by(_TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN, "asc")
        return self

    def order_by_unit_price_minor_descending(self):
        self.query.order_by(_TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN, "desc")
        return self

    def order_by_discount_minor_ascending(self):
        self.query.order_by(_TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN, "asc")
        return self

    def order_by_discount_minor_descending(self):
        self.query.order_by(_TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN, "desc")
        return self

    def order_by_line_amount_minor_ascending(self):
        self.query.order_by(_TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN, "asc")
        return self

    def order_by_line_amount_minor_descending(self):
        self.query.order_by(_TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN, "desc")
        return self

    def order_by_unit_cost_minor_ascending(self):
        self.query.order_by(_TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN, "asc")
        return self

    def order_by_unit_cost_minor_descending(self):
        self.query.order_by(_TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN, "desc")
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

    def min_quantity(self):
        return self.min_quantity_as("minOfQuantity")

    def min_quantity_as(self, ret_name: str):
        self.query.min(_TeaqlFields.QUANTITY_PROPERTY_COLUMN, ret_name)
        return self
    def max_quantity(self):
        return self.max_quantity_as("maxOfQuantity")

    def max_quantity_as(self, ret_name: str):
        self.query.max(_TeaqlFields.QUANTITY_PROPERTY_COLUMN, ret_name)
        return self
    def sum_quantity(self):
        return self.sum_quantity_as("sumOfQuantity")

    def sum_quantity_as(self, ret_name: str):
        self.query.sum(_TeaqlFields.QUANTITY_PROPERTY_COLUMN, ret_name)
        return self
    def avg_quantity(self):
        return self.avg_quantity_as("avgOfQuantity")

    def avg_quantity_as(self, ret_name: str):
        self.query.avg(_TeaqlFields.QUANTITY_PROPERTY_COLUMN, ret_name)
        return self
    def standardDeviation_quantity(self):
        return self.standardDeviation_quantity_as("standardDeviationOfQuantity")

    def standardDeviation_quantity_as(self, ret_name: str):
        self.query.standardDeviation(_TeaqlFields.QUANTITY_PROPERTY_COLUMN, ret_name)
        return self
    def squareRootOfPopulationStandardDeviation_quantity(self):
        return self.squareRootOfPopulationStandardDeviation_quantity_as("squareRootOfPopulationStandardDeviationOfQuantity")

    def squareRootOfPopulationStandardDeviation_quantity_as(self, ret_name: str):
        self.query.squareRootOfPopulationStandardDeviation(_TeaqlFields.QUANTITY_PROPERTY_COLUMN, ret_name)
        return self
    def sampleVariance_quantity(self):
        return self.sampleVariance_quantity_as("sampleVarianceOfQuantity")

    def sampleVariance_quantity_as(self, ret_name: str):
        self.query.sampleVariance(_TeaqlFields.QUANTITY_PROPERTY_COLUMN, ret_name)
        return self
    def samplePopulationVariance_quantity(self):
        return self.samplePopulationVariance_quantity_as("samplePopulationVarianceOfQuantity")

    def samplePopulationVariance_quantity_as(self, ret_name: str):
        self.query.samplePopulationVariance(_TeaqlFields.QUANTITY_PROPERTY_COLUMN, ret_name)
        return self
    def min_unit_price_minor(self):
        return self.min_unit_price_minor_as("minOfUnitPriceMinor")

    def min_unit_price_minor_as(self, ret_name: str):
        self.query.min(_TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def max_unit_price_minor(self):
        return self.max_unit_price_minor_as("maxOfUnitPriceMinor")

    def max_unit_price_minor_as(self, ret_name: str):
        self.query.max(_TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def sum_unit_price_minor(self):
        return self.sum_unit_price_minor_as("sumOfUnitPriceMinor")

    def sum_unit_price_minor_as(self, ret_name: str):
        self.query.sum(_TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def avg_unit_price_minor(self):
        return self.avg_unit_price_minor_as("avgOfUnitPriceMinor")

    def avg_unit_price_minor_as(self, ret_name: str):
        self.query.avg(_TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def standardDeviation_unit_price_minor(self):
        return self.standardDeviation_unit_price_minor_as("standardDeviationOfUnitPriceMinor")

    def standardDeviation_unit_price_minor_as(self, ret_name: str):
        self.query.standardDeviation(_TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def squareRootOfPopulationStandardDeviation_unit_price_minor(self):
        return self.squareRootOfPopulationStandardDeviation_unit_price_minor_as("squareRootOfPopulationStandardDeviationOfUnitPriceMinor")

    def squareRootOfPopulationStandardDeviation_unit_price_minor_as(self, ret_name: str):
        self.query.squareRootOfPopulationStandardDeviation(_TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def sampleVariance_unit_price_minor(self):
        return self.sampleVariance_unit_price_minor_as("sampleVarianceOfUnitPriceMinor")

    def sampleVariance_unit_price_minor_as(self, ret_name: str):
        self.query.sampleVariance(_TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def samplePopulationVariance_unit_price_minor(self):
        return self.samplePopulationVariance_unit_price_minor_as("samplePopulationVarianceOfUnitPriceMinor")

    def samplePopulationVariance_unit_price_minor_as(self, ret_name: str):
        self.query.samplePopulationVariance(_TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def min_discount_minor(self):
        return self.min_discount_minor_as("minOfDiscountMinor")

    def min_discount_minor_as(self, ret_name: str):
        self.query.min(_TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def max_discount_minor(self):
        return self.max_discount_minor_as("maxOfDiscountMinor")

    def max_discount_minor_as(self, ret_name: str):
        self.query.max(_TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def sum_discount_minor(self):
        return self.sum_discount_minor_as("sumOfDiscountMinor")

    def sum_discount_minor_as(self, ret_name: str):
        self.query.sum(_TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def avg_discount_minor(self):
        return self.avg_discount_minor_as("avgOfDiscountMinor")

    def avg_discount_minor_as(self, ret_name: str):
        self.query.avg(_TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def standardDeviation_discount_minor(self):
        return self.standardDeviation_discount_minor_as("standardDeviationOfDiscountMinor")

    def standardDeviation_discount_minor_as(self, ret_name: str):
        self.query.standardDeviation(_TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def squareRootOfPopulationStandardDeviation_discount_minor(self):
        return self.squareRootOfPopulationStandardDeviation_discount_minor_as("squareRootOfPopulationStandardDeviationOfDiscountMinor")

    def squareRootOfPopulationStandardDeviation_discount_minor_as(self, ret_name: str):
        self.query.squareRootOfPopulationStandardDeviation(_TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def sampleVariance_discount_minor(self):
        return self.sampleVariance_discount_minor_as("sampleVarianceOfDiscountMinor")

    def sampleVariance_discount_minor_as(self, ret_name: str):
        self.query.sampleVariance(_TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def samplePopulationVariance_discount_minor(self):
        return self.samplePopulationVariance_discount_minor_as("samplePopulationVarianceOfDiscountMinor")

    def samplePopulationVariance_discount_minor_as(self, ret_name: str):
        self.query.samplePopulationVariance(_TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def min_line_amount_minor(self):
        return self.min_line_amount_minor_as("minOfLineAmountMinor")

    def min_line_amount_minor_as(self, ret_name: str):
        self.query.min(_TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def max_line_amount_minor(self):
        return self.max_line_amount_minor_as("maxOfLineAmountMinor")

    def max_line_amount_minor_as(self, ret_name: str):
        self.query.max(_TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def sum_line_amount_minor(self):
        return self.sum_line_amount_minor_as("sumOfLineAmountMinor")

    def sum_line_amount_minor_as(self, ret_name: str):
        self.query.sum(_TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def avg_line_amount_minor(self):
        return self.avg_line_amount_minor_as("avgOfLineAmountMinor")

    def avg_line_amount_minor_as(self, ret_name: str):
        self.query.avg(_TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def standardDeviation_line_amount_minor(self):
        return self.standardDeviation_line_amount_minor_as("standardDeviationOfLineAmountMinor")

    def standardDeviation_line_amount_minor_as(self, ret_name: str):
        self.query.standardDeviation(_TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def squareRootOfPopulationStandardDeviation_line_amount_minor(self):
        return self.squareRootOfPopulationStandardDeviation_line_amount_minor_as("squareRootOfPopulationStandardDeviationOfLineAmountMinor")

    def squareRootOfPopulationStandardDeviation_line_amount_minor_as(self, ret_name: str):
        self.query.squareRootOfPopulationStandardDeviation(_TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def sampleVariance_line_amount_minor(self):
        return self.sampleVariance_line_amount_minor_as("sampleVarianceOfLineAmountMinor")

    def sampleVariance_line_amount_minor_as(self, ret_name: str):
        self.query.sampleVariance(_TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def samplePopulationVariance_line_amount_minor(self):
        return self.samplePopulationVariance_line_amount_minor_as("samplePopulationVarianceOfLineAmountMinor")

    def samplePopulationVariance_line_amount_minor_as(self, ret_name: str):
        self.query.samplePopulationVariance(_TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def min_unit_cost_minor(self):
        return self.min_unit_cost_minor_as("minOfUnitCostMinor")

    def min_unit_cost_minor_as(self, ret_name: str):
        self.query.min(_TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def max_unit_cost_minor(self):
        return self.max_unit_cost_minor_as("maxOfUnitCostMinor")

    def max_unit_cost_minor_as(self, ret_name: str):
        self.query.max(_TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def sum_unit_cost_minor(self):
        return self.sum_unit_cost_minor_as("sumOfUnitCostMinor")

    def sum_unit_cost_minor_as(self, ret_name: str):
        self.query.sum(_TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def avg_unit_cost_minor(self):
        return self.avg_unit_cost_minor_as("avgOfUnitCostMinor")

    def avg_unit_cost_minor_as(self, ret_name: str):
        self.query.avg(_TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def standardDeviation_unit_cost_minor(self):
        return self.standardDeviation_unit_cost_minor_as("standardDeviationOfUnitCostMinor")

    def standardDeviation_unit_cost_minor_as(self, ret_name: str):
        self.query.standardDeviation(_TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def squareRootOfPopulationStandardDeviation_unit_cost_minor(self):
        return self.squareRootOfPopulationStandardDeviation_unit_cost_minor_as("squareRootOfPopulationStandardDeviationOfUnitCostMinor")

    def squareRootOfPopulationStandardDeviation_unit_cost_minor_as(self, ret_name: str):
        self.query.squareRootOfPopulationStandardDeviation(_TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def sampleVariance_unit_cost_minor(self):
        return self.sampleVariance_unit_cost_minor_as("sampleVarianceOfUnitCostMinor")

    def sampleVariance_unit_cost_minor_as(self, ret_name: str):
        self.query.sampleVariance(_TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def samplePopulationVariance_unit_cost_minor(self):
        return self.samplePopulationVariance_unit_cost_minor_as("samplePopulationVarianceOfUnitCostMinor")

    def samplePopulationVariance_unit_cost_minor_as(self, ret_name: str):
        self.query.samplePopulationVariance(_TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def group_by_id(self):
        self.query.group_by(_TeaqlFields.ID_PROPERTY_COLUMN)
        return self

    def group_by_id_as(self, ret_name: str):
        self.query.group_by(_TeaqlFields.ID_PROPERTY_COLUMN)
        self.query.project_expr(ret_name, column(_TeaqlFields.ID_PROPERTY_COLUMN))
        return self
    def group_by_sales_order(self):
        self.query.group_by(_TeaqlFields.SALES_ORDER_PROPERTY_COLUMN)
        return self

    def group_by_sales_order_as(self, ret_name: str):
        self.query.group_by(_TeaqlFields.SALES_ORDER_PROPERTY_COLUMN)
        self.query.project_expr(ret_name, column(_TeaqlFields.SALES_ORDER_PROPERTY_COLUMN))
        return self
    def group_by_stock_item(self):
        self.query.group_by(_TeaqlFields.STOCK_ITEM_PROPERTY_COLUMN)
        return self

    def group_by_stock_item_as(self, ret_name: str):
        self.query.group_by(_TeaqlFields.STOCK_ITEM_PROPERTY_COLUMN)
        self.query.project_expr(ret_name, column(_TeaqlFields.STOCK_ITEM_PROPERTY_COLUMN))
        return self
    def group_by_quantity(self):
        self.query.group_by(_TeaqlFields.QUANTITY_PROPERTY_COLUMN)
        return self

    def group_by_quantity_as(self, ret_name: str):
        self.query.group_by(_TeaqlFields.QUANTITY_PROPERTY_COLUMN)
        self.query.project_expr(ret_name, column(_TeaqlFields.QUANTITY_PROPERTY_COLUMN))
        return self
    def group_by_unit_price_minor(self):
        self.query.group_by(_TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN)
        return self

    def group_by_unit_price_minor_as(self, ret_name: str):
        self.query.group_by(_TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN)
        self.query.project_expr(ret_name, column(_TeaqlFields.UNIT_PRICE_MINOR_PROPERTY_COLUMN))
        return self
    def group_by_discount_minor(self):
        self.query.group_by(_TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN)
        return self

    def group_by_discount_minor_as(self, ret_name: str):
        self.query.group_by(_TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN)
        self.query.project_expr(ret_name, column(_TeaqlFields.DISCOUNT_MINOR_PROPERTY_COLUMN))
        return self
    def group_by_line_amount_minor(self):
        self.query.group_by(_TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN)
        return self

    def group_by_line_amount_minor_as(self, ret_name: str):
        self.query.group_by(_TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN)
        self.query.project_expr(ret_name, column(_TeaqlFields.LINE_AMOUNT_MINOR_PROPERTY_COLUMN))
        return self
    def group_by_unit_cost_minor(self):
        self.query.group_by(_TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN)
        return self

    def group_by_unit_cost_minor_as(self, ret_name: str):
        self.query.group_by(_TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN)
        self.query.project_expr(ret_name, column(_TeaqlFields.UNIT_COST_MINOR_PROPERTY_COLUMN))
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
    def select_return_credit_list(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.select_return_credit_list_with(ReturnCreditRequest())

    def select_return_credit_list_with(self, child_request):
        self.query.relation_query("return_credit_list", child_request.query,
            QueryOperation("relation-select", "select_return_credit_list_with", relation="return_credit_list"))
        return self
    def have_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.with_return_credit_list_matching(ReturnCreditRequest())

    def have_no_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.without_return_credit_list_matching(ReturnCreditRequest())

    def with_return_credit_list_matching(self, child_request):
        child_request.query.projection = ["sales_line"]
        self.query.and_filter(in_subquery(column("id"), "ReturnCredit", child_request.query))
        return self

    def without_return_credit_list_matching(self, child_request):
        child_request.query.projection = ["sales_line"]
        self.query.and_filter(not_in_subquery(column("id"), "ReturnCredit", child_request.query))
        return self
    def count_return_credits(self):
        return self.count_return_credits_as("count_return_credits")

    def count_return_credits_as(self, alias: str):
        from requests.return_credit_request import ReturnCreditRequest
        self.count_return_credits_with(alias, ReturnCreditRequest())
        self.query.relation_aggregates[-1].operation = QueryOperation(
            "relation-count", "count_return_credits_as", alias, "return_credit_list")
        return self

    def count_return_credits_with(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.count_field("id", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("return_credit_list", alias, query, True,
                QueryOperation("relation-count", "count_return_credits_with", alias, "return_credit_list"))
        )
        return self

    def min_returned_units_of_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.min_returned_units_of_return_credits_as(
            "min_returned_units_of_return_credits", ReturnCreditRequest())

    def min_returned_units_of_return_credits_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.min("returned_units", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("return_credit_list", alias, query, True,
                QueryOperation("aggregate", "min_returned_units_of_return_credits_as", alias, "return_credit_list"))
        )
        return self
    def max_returned_units_of_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.max_returned_units_of_return_credits_as(
            "max_returned_units_of_return_credits", ReturnCreditRequest())

    def max_returned_units_of_return_credits_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.max("returned_units", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("return_credit_list", alias, query, True,
                QueryOperation("aggregate", "max_returned_units_of_return_credits_as", alias, "return_credit_list"))
        )
        return self
    def sum_returned_units_of_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.sum_returned_units_of_return_credits_as(
            "sum_returned_units_of_return_credits", ReturnCreditRequest())

    def sum_returned_units_of_return_credits_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sum("returned_units", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("return_credit_list", alias, query, True,
                QueryOperation("aggregate", "sum_returned_units_of_return_credits_as", alias, "return_credit_list"))
        )
        return self
    def avg_returned_units_of_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.avg_returned_units_of_return_credits_as(
            "avg_returned_units_of_return_credits", ReturnCreditRequest())

    def avg_returned_units_of_return_credits_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.avg("returned_units", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("return_credit_list", alias, query, True,
                QueryOperation("aggregate", "avg_returned_units_of_return_credits_as", alias, "return_credit_list"))
        )
        return self
    def standardDeviation_returned_units_of_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.standardDeviation_returned_units_of_return_credits_as(
            "standardDeviation_returned_units_of_return_credits", ReturnCreditRequest())

    def standardDeviation_returned_units_of_return_credits_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.standardDeviation("returned_units", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("return_credit_list", alias, query, True,
                QueryOperation("aggregate", "standardDeviation_returned_units_of_return_credits_as", alias, "return_credit_list"))
        )
        return self
    def squareRootOfPopulationStandardDeviation_returned_units_of_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.squareRootOfPopulationStandardDeviation_returned_units_of_return_credits_as(
            "squareRootOfPopulationStandardDeviation_returned_units_of_return_credits", ReturnCreditRequest())

    def squareRootOfPopulationStandardDeviation_returned_units_of_return_credits_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.squareRootOfPopulationStandardDeviation("returned_units", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("return_credit_list", alias, query, True,
                QueryOperation("aggregate", "squareRootOfPopulationStandardDeviation_returned_units_of_return_credits_as", alias, "return_credit_list"))
        )
        return self
    def sampleVariance_returned_units_of_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.sampleVariance_returned_units_of_return_credits_as(
            "sampleVariance_returned_units_of_return_credits", ReturnCreditRequest())

    def sampleVariance_returned_units_of_return_credits_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sampleVariance("returned_units", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("return_credit_list", alias, query, True,
                QueryOperation("aggregate", "sampleVariance_returned_units_of_return_credits_as", alias, "return_credit_list"))
        )
        return self
    def samplePopulationVariance_returned_units_of_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.samplePopulationVariance_returned_units_of_return_credits_as(
            "samplePopulationVariance_returned_units_of_return_credits", ReturnCreditRequest())

    def samplePopulationVariance_returned_units_of_return_credits_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.samplePopulationVariance("returned_units", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("return_credit_list", alias, query, True,
                QueryOperation("aggregate", "samplePopulationVariance_returned_units_of_return_credits_as", alias, "return_credit_list"))
        )
        return self
    def min_refund_minor_of_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.min_refund_minor_of_return_credits_as(
            "min_refund_minor_of_return_credits", ReturnCreditRequest())

    def min_refund_minor_of_return_credits_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.min("refund_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("return_credit_list", alias, query, True,
                QueryOperation("aggregate", "min_refund_minor_of_return_credits_as", alias, "return_credit_list"))
        )
        return self
    def max_refund_minor_of_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.max_refund_minor_of_return_credits_as(
            "max_refund_minor_of_return_credits", ReturnCreditRequest())

    def max_refund_minor_of_return_credits_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.max("refund_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("return_credit_list", alias, query, True,
                QueryOperation("aggregate", "max_refund_minor_of_return_credits_as", alias, "return_credit_list"))
        )
        return self
    def sum_refund_minor_of_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.sum_refund_minor_of_return_credits_as(
            "sum_refund_minor_of_return_credits", ReturnCreditRequest())

    def sum_refund_minor_of_return_credits_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sum("refund_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("return_credit_list", alias, query, True,
                QueryOperation("aggregate", "sum_refund_minor_of_return_credits_as", alias, "return_credit_list"))
        )
        return self
    def avg_refund_minor_of_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.avg_refund_minor_of_return_credits_as(
            "avg_refund_minor_of_return_credits", ReturnCreditRequest())

    def avg_refund_minor_of_return_credits_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.avg("refund_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("return_credit_list", alias, query, True,
                QueryOperation("aggregate", "avg_refund_minor_of_return_credits_as", alias, "return_credit_list"))
        )
        return self
    def standardDeviation_refund_minor_of_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.standardDeviation_refund_minor_of_return_credits_as(
            "standardDeviation_refund_minor_of_return_credits", ReturnCreditRequest())

    def standardDeviation_refund_minor_of_return_credits_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.standardDeviation("refund_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("return_credit_list", alias, query, True,
                QueryOperation("aggregate", "standardDeviation_refund_minor_of_return_credits_as", alias, "return_credit_list"))
        )
        return self
    def squareRootOfPopulationStandardDeviation_refund_minor_of_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.squareRootOfPopulationStandardDeviation_refund_minor_of_return_credits_as(
            "squareRootOfPopulationStandardDeviation_refund_minor_of_return_credits", ReturnCreditRequest())

    def squareRootOfPopulationStandardDeviation_refund_minor_of_return_credits_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.squareRootOfPopulationStandardDeviation("refund_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("return_credit_list", alias, query, True,
                QueryOperation("aggregate", "squareRootOfPopulationStandardDeviation_refund_minor_of_return_credits_as", alias, "return_credit_list"))
        )
        return self
    def sampleVariance_refund_minor_of_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.sampleVariance_refund_minor_of_return_credits_as(
            "sampleVariance_refund_minor_of_return_credits", ReturnCreditRequest())

    def sampleVariance_refund_minor_of_return_credits_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sampleVariance("refund_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("return_credit_list", alias, query, True,
                QueryOperation("aggregate", "sampleVariance_refund_minor_of_return_credits_as", alias, "return_credit_list"))
        )
        return self
    def samplePopulationVariance_refund_minor_of_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.samplePopulationVariance_refund_minor_of_return_credits_as(
            "samplePopulationVariance_refund_minor_of_return_credits", ReturnCreditRequest())

    def samplePopulationVariance_refund_minor_of_return_credits_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.samplePopulationVariance("refund_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("return_credit_list", alias, query, True,
                QueryOperation("aggregate", "samplePopulationVariance_refund_minor_of_return_credits_as", alias, "return_credit_list"))
        )
        return self
    def min_recovered_cost_minor_of_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.min_recovered_cost_minor_of_return_credits_as(
            "min_recovered_cost_minor_of_return_credits", ReturnCreditRequest())

    def min_recovered_cost_minor_of_return_credits_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.min("recovered_cost_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("return_credit_list", alias, query, True,
                QueryOperation("aggregate", "min_recovered_cost_minor_of_return_credits_as", alias, "return_credit_list"))
        )
        return self
    def max_recovered_cost_minor_of_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.max_recovered_cost_minor_of_return_credits_as(
            "max_recovered_cost_minor_of_return_credits", ReturnCreditRequest())

    def max_recovered_cost_minor_of_return_credits_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.max("recovered_cost_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("return_credit_list", alias, query, True,
                QueryOperation("aggregate", "max_recovered_cost_minor_of_return_credits_as", alias, "return_credit_list"))
        )
        return self
    def sum_recovered_cost_minor_of_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.sum_recovered_cost_minor_of_return_credits_as(
            "sum_recovered_cost_minor_of_return_credits", ReturnCreditRequest())

    def sum_recovered_cost_minor_of_return_credits_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sum("recovered_cost_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("return_credit_list", alias, query, True,
                QueryOperation("aggregate", "sum_recovered_cost_minor_of_return_credits_as", alias, "return_credit_list"))
        )
        return self
    def avg_recovered_cost_minor_of_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.avg_recovered_cost_minor_of_return_credits_as(
            "avg_recovered_cost_minor_of_return_credits", ReturnCreditRequest())

    def avg_recovered_cost_minor_of_return_credits_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.avg("recovered_cost_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("return_credit_list", alias, query, True,
                QueryOperation("aggregate", "avg_recovered_cost_minor_of_return_credits_as", alias, "return_credit_list"))
        )
        return self
    def standardDeviation_recovered_cost_minor_of_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.standardDeviation_recovered_cost_minor_of_return_credits_as(
            "standardDeviation_recovered_cost_minor_of_return_credits", ReturnCreditRequest())

    def standardDeviation_recovered_cost_minor_of_return_credits_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.standardDeviation("recovered_cost_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("return_credit_list", alias, query, True,
                QueryOperation("aggregate", "standardDeviation_recovered_cost_minor_of_return_credits_as", alias, "return_credit_list"))
        )
        return self
    def squareRootOfPopulationStandardDeviation_recovered_cost_minor_of_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.squareRootOfPopulationStandardDeviation_recovered_cost_minor_of_return_credits_as(
            "squareRootOfPopulationStandardDeviation_recovered_cost_minor_of_return_credits", ReturnCreditRequest())

    def squareRootOfPopulationStandardDeviation_recovered_cost_minor_of_return_credits_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.squareRootOfPopulationStandardDeviation("recovered_cost_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("return_credit_list", alias, query, True,
                QueryOperation("aggregate", "squareRootOfPopulationStandardDeviation_recovered_cost_minor_of_return_credits_as", alias, "return_credit_list"))
        )
        return self
    def sampleVariance_recovered_cost_minor_of_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.sampleVariance_recovered_cost_minor_of_return_credits_as(
            "sampleVariance_recovered_cost_minor_of_return_credits", ReturnCreditRequest())

    def sampleVariance_recovered_cost_minor_of_return_credits_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sampleVariance("recovered_cost_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("return_credit_list", alias, query, True,
                QueryOperation("aggregate", "sampleVariance_recovered_cost_minor_of_return_credits_as", alias, "return_credit_list"))
        )
        return self
    def samplePopulationVariance_recovered_cost_minor_of_return_credits(self):
        from requests.return_credit_request import ReturnCreditRequest
        return self.samplePopulationVariance_recovered_cost_minor_of_return_credits_as(
            "samplePopulationVariance_recovered_cost_minor_of_return_credits", ReturnCreditRequest())

    def samplePopulationVariance_recovered_cost_minor_of_return_credits_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.samplePopulationVariance("recovered_cost_minor", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("return_credit_list", alias, query, True,
                QueryOperation("aggregate", "samplePopulationVariance_recovered_cost_minor_of_return_credits_as", alias, "return_credit_list"))
        )
        return self
    def stats_from_return_credits(self, child_request: "ReturnCreditRequest"):
        return self.stats_from_return_credits_as("refinements", child_request)

    def stats_from_return_credits_as(self, alias: str, child_request: "ReturnCreditRequest", single_result: bool = False):
        from requests.return_credit_request import ReturnCreditRequest
        if not isinstance(child_request, ReturnCreditRequest):
            raise TypeError("Expected ReturnCreditRequest for return_credit_list")
        if not hasattr(self.query, "stats_from"):
            raise RuntimeError("Grouped statistics require a runtime with SelectQuery.stats_from")
        self.query.stats_from("return_credit_list", alias, child_request.query, single_result,
            QueryOperation("aggregate", "stats_from_return_credits_as", alias, "return_credit_list"))
        return self
    def facet_by_sales_order_as(self, name: str, request: QuerySelection,
                                      include_all_facets: bool = True):
        self.query.facet_by(name, _TeaqlFields.SALES_ORDER_PROPERTY_COLUMN, request.query, include_all_facets,
            QueryOperation("facet", "facet_by_sales_order_as", name, _TeaqlFields.SALES_ORDER_PROPERTY_COLUMN))
        return self

    def facet_by_stock_item_as(self, name: str, request: QuerySelection,
                                      include_all_facets: bool = True):
        self.query.facet_by(name, _TeaqlFields.STOCK_ITEM_PROPERTY_COLUMN, request.query, include_all_facets,
            QueryOperation("facet", "facet_by_stock_item_as", name, _TeaqlFields.STOCK_ITEM_PROPERTY_COLUMN))
        return self


class ExecutableSalesLineRequest:
    def __init__(self, request):
        self._request = request

    def comment(self, c: str):
        self._request.comment(c)
        return self

    async def new_entity(self, context) -> SalesLine:
        request = self._request
        QueryIntent(request._comment, request._purpose)
        identity = await context.next_id("SalesLine")
        entity = context.initialize_entity("SalesLine", SalesLine._teaql_from_reserved_id(identity))
        if not isinstance(entity, SalesLine):
            raise TypeError("entity initializer returned an incompatible SalesLine")
        return entity

    async def execute_for_result(self, context):
        self = self._request
        req = QueryRequest(self.query, _comment=self._comment, _purpose=self._purpose)
        req = context.prepare_query_request(req)
        service = context.require_resource("dataService")
        return await service.query(context, req)

    async def execute_for_rows(self, context):
        return (await self.execute_for_result(context)).rows

    async def execute_for_list(self, context) -> SmartList[SalesLine]:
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
            lambda row: SalesLine._teaql_from_record(_entity_root=EntityRoot(), **row),
            count_operation=operation, count_alias=request._page_count_alias)

    async def execute_for_one(self, context):
        request = deepcopy(self._request)
        request.limit(1)
        entities = await ExecutableSalesLineRequest(request).execute_for_list(context)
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
            lambda row: SalesLine._teaql_from_record(_entity_root=EntityRoot(), **row), chunk_size)
