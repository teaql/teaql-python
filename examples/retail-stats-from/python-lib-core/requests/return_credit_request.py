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
from models.return_credit import _TeaqlFields, ReturnCredit
from typing import TYPE_CHECKING, Protocol

class QuerySelection(Protocol):
    query: SelectQuery

class ReturnCreditRequest:
    def __init__(self, minimal=False):
        self.query = SelectQuery("ReturnCredit")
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
        return ExecutableReturnCreditRequest(self)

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
        self.query.project(_TeaqlFields.ID_PROPERTY_COLUMN, _TeaqlFields.SALES_LINE_PROPERTY_COLUMN, _TeaqlFields.REFUND_STATUS_PROPERTY_COLUMN, _TeaqlFields.CREDIT_NUMBER_PROPERTY_COLUMN, _TeaqlFields.CREDIT_DATE_PROPERTY_COLUMN, _TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN, _TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN, _TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN, _TeaqlFields.CREATE_TIME_PROPERTY_COLUMN, _TeaqlFields.UPDATE_TIME_PROPERTY_COLUMN, _TeaqlFields.VERSION_PROPERTY_COLUMN)
        return self

    def select_id(self):
        self.query.project(_TeaqlFields.ID_PROPERTY_COLUMN)
        return self



    def select_credit_number(self):
        self.query.project(_TeaqlFields.CREDIT_NUMBER_PROPERTY_COLUMN)
        return self

    def select_credit_date(self):
        self.query.project(_TeaqlFields.CREDIT_DATE_PROPERTY_COLUMN)
        return self

    def select_returned_units(self):
        self.query.project(_TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN)
        return self

    def select_refund_minor(self):
        self.query.project(_TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN)
        return self

    def select_recovered_cost_minor(self):
        self.query.project(_TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN)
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

    def select_sales_line_with(self, child_request):
        self.query.project(_TeaqlFields.SALES_LINE_PROPERTY_COLUMN)
        self.query.relation_query(_TeaqlFields.SALES_LINE_PROPERTY_COLUMN, child_request.query,
            QueryOperation("relation-select", "select_sales_line_with", relation=_TeaqlFields.SALES_LINE_PROPERTY_COLUMN))
        return self
    def select_refund_status_with(self, child_request):
        self.query.project(_TeaqlFields.REFUND_STATUS_PROPERTY_COLUMN)
        self.query.relation_query(_TeaqlFields.REFUND_STATUS_PROPERTY_COLUMN, child_request.query,
            QueryOperation("relation-select", "select_refund_status_with", relation=_TeaqlFields.REFUND_STATUS_PROPERTY_COLUMN))
        return self
    def with_sales_line_matching(self, child_request):
        child_request.query.projection = ["id"]
        self.query.and_filter(in_subquery(column(_TeaqlFields.SALES_LINE_PROPERTY_COLUMN), "SalesLine", child_request.query))
        return self

    def without_sales_line_matching(self, child_request):
        child_request.query.projection = ["id"]
        self.query.and_filter(not_in_subquery(column(_TeaqlFields.SALES_LINE_PROPERTY_COLUMN), "SalesLine", child_request.query))
        return self

    def have_sales_line(self):
        self.query.and_filter(is_not_null(column(_TeaqlFields.SALES_LINE_PROPERTY_COLUMN)))
        return self

    def have_no_sales_line(self):
        self.query.and_filter(is_null(column(_TeaqlFields.SALES_LINE_PROPERTY_COLUMN)))
        return self
    def with_refund_status_matching(self, child_request):
        child_request.query.projection = ["id"]
        self.query.and_filter(in_subquery(column(_TeaqlFields.REFUND_STATUS_PROPERTY_COLUMN), "RefundStatus", child_request.query))
        return self

    def without_refund_status_matching(self, child_request):
        child_request.query.projection = ["id"]
        self.query.and_filter(not_in_subquery(column(_TeaqlFields.REFUND_STATUS_PROPERTY_COLUMN), "RefundStatus", child_request.query))
        return self

    def have_refund_status(self):
        self.query.and_filter(is_not_null(column(_TeaqlFields.REFUND_STATUS_PROPERTY_COLUMN)))
        return self

    def have_no_refund_status(self):
        self.query.and_filter(is_null(column(_TeaqlFields.REFUND_STATUS_PROPERTY_COLUMN)))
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

    def filter_by_sales_line(self, val):
        self.query.and_filter(eq(_TeaqlFields.SALES_LINE_PROPERTY_COLUMN, val))
        return self

    def filter_by_refund_status(self, val):
        self.query.and_filter(eq(_TeaqlFields.REFUND_STATUS_PROPERTY_COLUMN, val))
        return self
    def with_refund_status_is_requested(self):
        self.query.and_filter(eq(_TeaqlFields.REFUND_STATUS_PROPERTY_COLUMN, 1001))
        return self
    def with_refund_status_is_settled(self):
        self.query.and_filter(eq(_TeaqlFields.REFUND_STATUS_PROPERTY_COLUMN, 1002))
        return self
    def with_refund_status_is_rejected(self):
        self.query.and_filter(eq(_TeaqlFields.REFUND_STATUS_PROPERTY_COLUMN, 1003))
        return self

    def with_credit_number_containing(self, val: str):
        self.query.and_filter(contain(_TeaqlFields.CREDIT_NUMBER_PROPERTY_COLUMN, val))
        return self

    def with_credit_number_not_containing(self, val: str):
        self.query.and_filter(not_contain(_TeaqlFields.CREDIT_NUMBER_PROPERTY_COLUMN, val))
        return self

    def with_credit_number_starting_with(self, val: str):
        self.query.and_filter(begin_with(_TeaqlFields.CREDIT_NUMBER_PROPERTY_COLUMN, val))
        return self

    def with_credit_number_not_starting_with(self, val: str):
        self.query.and_filter(not_begin_with(_TeaqlFields.CREDIT_NUMBER_PROPERTY_COLUMN, val))
        return self

    def with_credit_number_ending_with(self, val: str):
        self.query.and_filter(end_with(_TeaqlFields.CREDIT_NUMBER_PROPERTY_COLUMN, val))
        return self

    def with_credit_number_not_ending_with(self, val: str):
        self.query.and_filter(not_end_with(_TeaqlFields.CREDIT_NUMBER_PROPERTY_COLUMN, val))
        return self

    def with_credit_number_sounding_like(self, val: str):
        self.query.and_filter(sound_like(_TeaqlFields.CREDIT_NUMBER_PROPERTY_COLUMN, val))
        return self

    def with_credit_number_is(self, val: str):
        self.query.and_filter(eq(_TeaqlFields.CREDIT_NUMBER_PROPERTY_COLUMN, val))
        return self
    def with_credit_number_is_not(self, val):
        self.query.and_filter(ne(_TeaqlFields.CREDIT_NUMBER_PROPERTY_COLUMN, val))
        return self

    def with_credit_number_in(self, *vals):
        self.query.and_filter(in_list(_TeaqlFields.CREDIT_NUMBER_PROPERTY_COLUMN, list(vals)))
        return self

    def with_credit_number_not_in(self, *vals):
        self.query.and_filter(not_in_list(_TeaqlFields.CREDIT_NUMBER_PROPERTY_COLUMN, list(vals)))
        return self

    def with_credit_number_greater_than(self, val):
        self.query.and_filter(gt(_TeaqlFields.CREDIT_NUMBER_PROPERTY_COLUMN, val))
        return self

    def with_credit_number_greater_than_or_equal_to(self, val):
        self.query.and_filter(gte(_TeaqlFields.CREDIT_NUMBER_PROPERTY_COLUMN, val))
        return self

    def with_credit_number_less_than(self, val):
        self.query.and_filter(lt(_TeaqlFields.CREDIT_NUMBER_PROPERTY_COLUMN, val))
        return self

    def with_credit_number_less_than_or_equal_to(self, val):
        self.query.and_filter(lte(_TeaqlFields.CREDIT_NUMBER_PROPERTY_COLUMN, val))
        return self

    def with_credit_number_between(self, lower, upper):
        self.query.and_filter(between(column(_TeaqlFields.CREDIT_NUMBER_PROPERTY_COLUMN), value(lower), value(upper)))
        return self

    def with_credit_number_is_known(self):
        self.query.and_filter(is_not_null(column(_TeaqlFields.CREDIT_NUMBER_PROPERTY_COLUMN)))
        return self

    def with_credit_number_is_unknown(self):
        self.query.and_filter(is_null(column(_TeaqlFields.CREDIT_NUMBER_PROPERTY_COLUMN)))
        return self

    def with_credit_date_is(self, val):
        self.query.and_filter(eq(_TeaqlFields.CREDIT_DATE_PROPERTY_COLUMN, val))
        return self

    def with_credit_date_is_not(self, val):
        self.query.and_filter(ne(_TeaqlFields.CREDIT_DATE_PROPERTY_COLUMN, val))
        return self

    def with_credit_date_in(self, *vals):
        self.query.and_filter(in_list(_TeaqlFields.CREDIT_DATE_PROPERTY_COLUMN, list(vals)))
        return self

    def with_credit_date_not_in(self, *vals):
        self.query.and_filter(not_in_list(_TeaqlFields.CREDIT_DATE_PROPERTY_COLUMN, list(vals)))
        return self

    def with_credit_date_greater_than(self, val):
        self.query.and_filter(gt(_TeaqlFields.CREDIT_DATE_PROPERTY_COLUMN, val))
        return self

    def with_credit_date_greater_than_or_equal_to(self, val):
        self.query.and_filter(gte(_TeaqlFields.CREDIT_DATE_PROPERTY_COLUMN, val))
        return self

    def with_credit_date_less_than(self, val):
        self.query.and_filter(lt(_TeaqlFields.CREDIT_DATE_PROPERTY_COLUMN, val))
        return self

    def with_credit_date_less_than_or_equal_to(self, val):
        self.query.and_filter(lte(_TeaqlFields.CREDIT_DATE_PROPERTY_COLUMN, val))
        return self

    def with_credit_date_between(self, lower, upper):
        self.query.and_filter(between(column(_TeaqlFields.CREDIT_DATE_PROPERTY_COLUMN), value(lower), value(upper)))
        return self

    def with_credit_date_is_known(self):
        self.query.and_filter(is_not_null(column(_TeaqlFields.CREDIT_DATE_PROPERTY_COLUMN)))
        return self

    def with_credit_date_is_unknown(self):
        self.query.and_filter(is_null(column(_TeaqlFields.CREDIT_DATE_PROPERTY_COLUMN)))
        return self

    def with_returned_units_is(self, val):
        self.query.and_filter(eq(_TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN, val))
        return self

    def with_returned_units_is_not(self, val):
        self.query.and_filter(ne(_TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN, val))
        return self

    def with_returned_units_in(self, *vals):
        self.query.and_filter(in_list(_TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN, list(vals)))
        return self

    def with_returned_units_not_in(self, *vals):
        self.query.and_filter(not_in_list(_TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN, list(vals)))
        return self

    def with_returned_units_greater_than(self, val):
        self.query.and_filter(gt(_TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN, val))
        return self

    def with_returned_units_greater_than_or_equal_to(self, val):
        self.query.and_filter(gte(_TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN, val))
        return self

    def with_returned_units_less_than(self, val):
        self.query.and_filter(lt(_TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN, val))
        return self

    def with_returned_units_less_than_or_equal_to(self, val):
        self.query.and_filter(lte(_TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN, val))
        return self

    def with_returned_units_between(self, lower, upper):
        self.query.and_filter(between(column(_TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN), value(lower), value(upper)))
        return self

    def with_returned_units_is_known(self):
        self.query.and_filter(is_not_null(column(_TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN)))
        return self

    def with_returned_units_is_unknown(self):
        self.query.and_filter(is_null(column(_TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN)))
        return self

    def with_refund_minor_is(self, val):
        self.query.and_filter(eq(_TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_refund_minor_is_not(self, val):
        self.query.and_filter(ne(_TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_refund_minor_in(self, *vals):
        self.query.and_filter(in_list(_TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN, list(vals)))
        return self

    def with_refund_minor_not_in(self, *vals):
        self.query.and_filter(not_in_list(_TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN, list(vals)))
        return self

    def with_refund_minor_greater_than(self, val):
        self.query.and_filter(gt(_TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_refund_minor_greater_than_or_equal_to(self, val):
        self.query.and_filter(gte(_TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_refund_minor_less_than(self, val):
        self.query.and_filter(lt(_TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_refund_minor_less_than_or_equal_to(self, val):
        self.query.and_filter(lte(_TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_refund_minor_between(self, lower, upper):
        self.query.and_filter(between(column(_TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN), value(lower), value(upper)))
        return self

    def with_refund_minor_is_known(self):
        self.query.and_filter(is_not_null(column(_TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN)))
        return self

    def with_refund_minor_is_unknown(self):
        self.query.and_filter(is_null(column(_TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN)))
        return self

    def with_recovered_cost_minor_is(self, val):
        self.query.and_filter(eq(_TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_recovered_cost_minor_is_not(self, val):
        self.query.and_filter(ne(_TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_recovered_cost_minor_in(self, *vals):
        self.query.and_filter(in_list(_TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN, list(vals)))
        return self

    def with_recovered_cost_minor_not_in(self, *vals):
        self.query.and_filter(not_in_list(_TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN, list(vals)))
        return self

    def with_recovered_cost_minor_greater_than(self, val):
        self.query.and_filter(gt(_TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_recovered_cost_minor_greater_than_or_equal_to(self, val):
        self.query.and_filter(gte(_TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_recovered_cost_minor_less_than(self, val):
        self.query.and_filter(lt(_TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_recovered_cost_minor_less_than_or_equal_to(self, val):
        self.query.and_filter(lte(_TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN, val))
        return self

    def with_recovered_cost_minor_between(self, lower, upper):
        self.query.and_filter(between(column(_TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN), value(lower), value(upper)))
        return self

    def with_recovered_cost_minor_is_known(self):
        self.query.and_filter(is_not_null(column(_TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN)))
        return self

    def with_recovered_cost_minor_is_unknown(self):
        self.query.and_filter(is_null(column(_TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN)))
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



    def order_by_credit_number_ascending(self):
        self.query.order_by(_TeaqlFields.CREDIT_NUMBER_PROPERTY_COLUMN, "asc")
        return self

    def order_by_credit_number_descending(self):
        self.query.order_by(_TeaqlFields.CREDIT_NUMBER_PROPERTY_COLUMN, "desc")
        return self

    def order_by_credit_date_ascending(self):
        self.query.order_by(_TeaqlFields.CREDIT_DATE_PROPERTY_COLUMN, "asc")
        return self

    def order_by_credit_date_descending(self):
        self.query.order_by(_TeaqlFields.CREDIT_DATE_PROPERTY_COLUMN, "desc")
        return self

    def order_by_returned_units_ascending(self):
        self.query.order_by(_TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN, "asc")
        return self

    def order_by_returned_units_descending(self):
        self.query.order_by(_TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN, "desc")
        return self

    def order_by_refund_minor_ascending(self):
        self.query.order_by(_TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN, "asc")
        return self

    def order_by_refund_minor_descending(self):
        self.query.order_by(_TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN, "desc")
        return self

    def order_by_recovered_cost_minor_ascending(self):
        self.query.order_by(_TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN, "asc")
        return self

    def order_by_recovered_cost_minor_descending(self):
        self.query.order_by(_TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN, "desc")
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

    def min_returned_units(self):
        return self.min_returned_units_as("minOfReturnedUnits")

    def min_returned_units_as(self, ret_name: str):
        self.query.min(_TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN, ret_name)
        return self
    def max_returned_units(self):
        return self.max_returned_units_as("maxOfReturnedUnits")

    def max_returned_units_as(self, ret_name: str):
        self.query.max(_TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN, ret_name)
        return self
    def sum_returned_units(self):
        return self.sum_returned_units_as("sumOfReturnedUnits")

    def sum_returned_units_as(self, ret_name: str):
        self.query.sum(_TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN, ret_name)
        return self
    def avg_returned_units(self):
        return self.avg_returned_units_as("avgOfReturnedUnits")

    def avg_returned_units_as(self, ret_name: str):
        self.query.avg(_TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN, ret_name)
        return self
    def standardDeviation_returned_units(self):
        return self.standardDeviation_returned_units_as("standardDeviationOfReturnedUnits")

    def standardDeviation_returned_units_as(self, ret_name: str):
        self.query.standardDeviation(_TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN, ret_name)
        return self
    def squareRootOfPopulationStandardDeviation_returned_units(self):
        return self.squareRootOfPopulationStandardDeviation_returned_units_as("squareRootOfPopulationStandardDeviationOfReturnedUnits")

    def squareRootOfPopulationStandardDeviation_returned_units_as(self, ret_name: str):
        self.query.squareRootOfPopulationStandardDeviation(_TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN, ret_name)
        return self
    def sampleVariance_returned_units(self):
        return self.sampleVariance_returned_units_as("sampleVarianceOfReturnedUnits")

    def sampleVariance_returned_units_as(self, ret_name: str):
        self.query.sampleVariance(_TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN, ret_name)
        return self
    def samplePopulationVariance_returned_units(self):
        return self.samplePopulationVariance_returned_units_as("samplePopulationVarianceOfReturnedUnits")

    def samplePopulationVariance_returned_units_as(self, ret_name: str):
        self.query.samplePopulationVariance(_TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN, ret_name)
        return self
    def min_refund_minor(self):
        return self.min_refund_minor_as("minOfRefundMinor")

    def min_refund_minor_as(self, ret_name: str):
        self.query.min(_TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def max_refund_minor(self):
        return self.max_refund_minor_as("maxOfRefundMinor")

    def max_refund_minor_as(self, ret_name: str):
        self.query.max(_TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def sum_refund_minor(self):
        return self.sum_refund_minor_as("sumOfRefundMinor")

    def sum_refund_minor_as(self, ret_name: str):
        self.query.sum(_TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def avg_refund_minor(self):
        return self.avg_refund_minor_as("avgOfRefundMinor")

    def avg_refund_minor_as(self, ret_name: str):
        self.query.avg(_TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def standardDeviation_refund_minor(self):
        return self.standardDeviation_refund_minor_as("standardDeviationOfRefundMinor")

    def standardDeviation_refund_minor_as(self, ret_name: str):
        self.query.standardDeviation(_TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def squareRootOfPopulationStandardDeviation_refund_minor(self):
        return self.squareRootOfPopulationStandardDeviation_refund_minor_as("squareRootOfPopulationStandardDeviationOfRefundMinor")

    def squareRootOfPopulationStandardDeviation_refund_minor_as(self, ret_name: str):
        self.query.squareRootOfPopulationStandardDeviation(_TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def sampleVariance_refund_minor(self):
        return self.sampleVariance_refund_minor_as("sampleVarianceOfRefundMinor")

    def sampleVariance_refund_minor_as(self, ret_name: str):
        self.query.sampleVariance(_TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def samplePopulationVariance_refund_minor(self):
        return self.samplePopulationVariance_refund_minor_as("samplePopulationVarianceOfRefundMinor")

    def samplePopulationVariance_refund_minor_as(self, ret_name: str):
        self.query.samplePopulationVariance(_TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def min_recovered_cost_minor(self):
        return self.min_recovered_cost_minor_as("minOfRecoveredCostMinor")

    def min_recovered_cost_minor_as(self, ret_name: str):
        self.query.min(_TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def max_recovered_cost_minor(self):
        return self.max_recovered_cost_minor_as("maxOfRecoveredCostMinor")

    def max_recovered_cost_minor_as(self, ret_name: str):
        self.query.max(_TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def sum_recovered_cost_minor(self):
        return self.sum_recovered_cost_minor_as("sumOfRecoveredCostMinor")

    def sum_recovered_cost_minor_as(self, ret_name: str):
        self.query.sum(_TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def avg_recovered_cost_minor(self):
        return self.avg_recovered_cost_minor_as("avgOfRecoveredCostMinor")

    def avg_recovered_cost_minor_as(self, ret_name: str):
        self.query.avg(_TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def standardDeviation_recovered_cost_minor(self):
        return self.standardDeviation_recovered_cost_minor_as("standardDeviationOfRecoveredCostMinor")

    def standardDeviation_recovered_cost_minor_as(self, ret_name: str):
        self.query.standardDeviation(_TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def squareRootOfPopulationStandardDeviation_recovered_cost_minor(self):
        return self.squareRootOfPopulationStandardDeviation_recovered_cost_minor_as("squareRootOfPopulationStandardDeviationOfRecoveredCostMinor")

    def squareRootOfPopulationStandardDeviation_recovered_cost_minor_as(self, ret_name: str):
        self.query.squareRootOfPopulationStandardDeviation(_TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def sampleVariance_recovered_cost_minor(self):
        return self.sampleVariance_recovered_cost_minor_as("sampleVarianceOfRecoveredCostMinor")

    def sampleVariance_recovered_cost_minor_as(self, ret_name: str):
        self.query.sampleVariance(_TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def samplePopulationVariance_recovered_cost_minor(self):
        return self.samplePopulationVariance_recovered_cost_minor_as("samplePopulationVarianceOfRecoveredCostMinor")

    def samplePopulationVariance_recovered_cost_minor_as(self, ret_name: str):
        self.query.samplePopulationVariance(_TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN, ret_name)
        return self
    def group_by_id(self):
        self.query.group_by(_TeaqlFields.ID_PROPERTY_COLUMN)
        return self

    def group_by_id_as(self, ret_name: str):
        self.query.group_by(_TeaqlFields.ID_PROPERTY_COLUMN)
        self.query.project_expr(ret_name, column(_TeaqlFields.ID_PROPERTY_COLUMN))
        return self
    def group_by_sales_line(self):
        self.query.group_by(_TeaqlFields.SALES_LINE_PROPERTY_COLUMN)
        return self

    def group_by_sales_line_as(self, ret_name: str):
        self.query.group_by(_TeaqlFields.SALES_LINE_PROPERTY_COLUMN)
        self.query.project_expr(ret_name, column(_TeaqlFields.SALES_LINE_PROPERTY_COLUMN))
        return self
    def group_by_refund_status(self):
        self.query.group_by(_TeaqlFields.REFUND_STATUS_PROPERTY_COLUMN)
        return self

    def group_by_refund_status_as(self, ret_name: str):
        self.query.group_by(_TeaqlFields.REFUND_STATUS_PROPERTY_COLUMN)
        self.query.project_expr(ret_name, column(_TeaqlFields.REFUND_STATUS_PROPERTY_COLUMN))
        return self
    def group_by_credit_number(self):
        self.query.group_by(_TeaqlFields.CREDIT_NUMBER_PROPERTY_COLUMN)
        return self

    def group_by_credit_number_as(self, ret_name: str):
        self.query.group_by(_TeaqlFields.CREDIT_NUMBER_PROPERTY_COLUMN)
        self.query.project_expr(ret_name, column(_TeaqlFields.CREDIT_NUMBER_PROPERTY_COLUMN))
        return self
    def group_by_credit_date(self):
        self.query.group_by(_TeaqlFields.CREDIT_DATE_PROPERTY_COLUMN)
        return self

    def group_by_credit_date_as(self, ret_name: str):
        self.query.group_by(_TeaqlFields.CREDIT_DATE_PROPERTY_COLUMN)
        self.query.project_expr(ret_name, column(_TeaqlFields.CREDIT_DATE_PROPERTY_COLUMN))
        return self
    def group_by_returned_units(self):
        self.query.group_by(_TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN)
        return self

    def group_by_returned_units_as(self, ret_name: str):
        self.query.group_by(_TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN)
        self.query.project_expr(ret_name, column(_TeaqlFields.RETURNED_UNITS_PROPERTY_COLUMN))
        return self
    def group_by_refund_minor(self):
        self.query.group_by(_TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN)
        return self

    def group_by_refund_minor_as(self, ret_name: str):
        self.query.group_by(_TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN)
        self.query.project_expr(ret_name, column(_TeaqlFields.REFUND_MINOR_PROPERTY_COLUMN))
        return self
    def group_by_recovered_cost_minor(self):
        self.query.group_by(_TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN)
        return self

    def group_by_recovered_cost_minor_as(self, ret_name: str):
        self.query.group_by(_TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN)
        self.query.project_expr(ret_name, column(_TeaqlFields.RECOVERED_COST_MINOR_PROPERTY_COLUMN))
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
    def facet_by_sales_line_as(self, name: str, request: QuerySelection,
                                      include_all_facets: bool = True):
        self.query.facet_by(name, _TeaqlFields.SALES_LINE_PROPERTY_COLUMN, request.query, include_all_facets,
            QueryOperation("facet", "facet_by_sales_line_as", name, _TeaqlFields.SALES_LINE_PROPERTY_COLUMN))
        return self

    def facet_by_refund_status_as(self, name: str, request: QuerySelection,
                                      include_all_facets: bool = True):
        self.query.facet_by(name, _TeaqlFields.REFUND_STATUS_PROPERTY_COLUMN, request.query, include_all_facets,
            QueryOperation("facet", "facet_by_refund_status_as", name, _TeaqlFields.REFUND_STATUS_PROPERTY_COLUMN))
        return self


class ExecutableReturnCreditRequest:
    def __init__(self, request):
        self._request = request

    def comment(self, c: str):
        self._request.comment(c)
        return self

    async def new_entity(self, context) -> ReturnCredit:
        request = self._request
        QueryIntent(request._comment, request._purpose)
        identity = await context.next_id("ReturnCredit")
        entity = context.initialize_entity("ReturnCredit", ReturnCredit._teaql_from_reserved_id(identity))
        if not isinstance(entity, ReturnCredit):
            raise TypeError("entity initializer returned an incompatible ReturnCredit")
        return entity

    async def execute_for_result(self, context):
        self = self._request
        req = QueryRequest(self.query, _comment=self._comment, _purpose=self._purpose)
        req = context.prepare_query_request(req)
        service = context.require_resource("dataService")
        return await service.query(context, req)

    async def execute_for_rows(self, context):
        return (await self.execute_for_result(context)).rows

    async def execute_for_list(self, context) -> SmartList[ReturnCredit]:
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
            lambda row: ReturnCredit._teaql_from_record(_entity_root=EntityRoot(), **row),
            count_operation=operation, count_alias=request._page_count_alias)

    async def execute_for_one(self, context):
        request = deepcopy(self._request)
        request.limit(1)
        entities = await ExecutableReturnCreditRequest(request).execute_for_list(context)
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
            lambda row: ReturnCredit._teaql_from_record(_entity_root=EntityRoot(), **row), chunk_size)
