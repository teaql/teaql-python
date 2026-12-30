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
from models.sales_region import _TeaqlFields, SalesRegion
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from requests.retail_store_request import RetailStoreRequest

class QuerySelection(Protocol):
    query: SelectQuery

class SalesRegionRequest:
    def __init__(self, minimal=False):
        self.query = SelectQuery("SalesRegion")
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
        return ExecutableSalesRegionRequest(self)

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
        self.query.project(_TeaqlFields.ID_PROPERTY_COLUMN, _TeaqlFields.RETAIL_GROUP_PROPERTY_COLUMN, _TeaqlFields.REGION_CODE_PROPERTY_COLUMN, _TeaqlFields.NAME_PROPERTY_COLUMN, _TeaqlFields.CREATE_TIME_PROPERTY_COLUMN, _TeaqlFields.UPDATE_TIME_PROPERTY_COLUMN, _TeaqlFields.VERSION_PROPERTY_COLUMN)
        return self

    def select_id(self):
        self.query.project(_TeaqlFields.ID_PROPERTY_COLUMN)
        return self


    def select_region_code(self):
        self.query.project(_TeaqlFields.REGION_CODE_PROPERTY_COLUMN)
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

    def select_retail_group_with(self, child_request):
        self.query.project(_TeaqlFields.RETAIL_GROUP_PROPERTY_COLUMN)
        self.query.relation_query(_TeaqlFields.RETAIL_GROUP_PROPERTY_COLUMN, child_request.query,
            QueryOperation("relation-select", "select_retail_group_with", relation=_TeaqlFields.RETAIL_GROUP_PROPERTY_COLUMN))
        return self
    def with_retail_group_matching(self, child_request):
        child_request.query.projection = ["id"]
        self.query.and_filter(in_subquery(column(_TeaqlFields.RETAIL_GROUP_PROPERTY_COLUMN), "RetailGroup", child_request.query))
        return self

    def without_retail_group_matching(self, child_request):
        child_request.query.projection = ["id"]
        self.query.and_filter(not_in_subquery(column(_TeaqlFields.RETAIL_GROUP_PROPERTY_COLUMN), "RetailGroup", child_request.query))
        return self

    def have_retail_group(self):
        self.query.and_filter(is_not_null(column(_TeaqlFields.RETAIL_GROUP_PROPERTY_COLUMN)))
        return self

    def have_no_retail_group(self):
        self.query.and_filter(is_null(column(_TeaqlFields.RETAIL_GROUP_PROPERTY_COLUMN)))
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

    def filter_by_retail_group(self, val):
        self.query.and_filter(eq(_TeaqlFields.RETAIL_GROUP_PROPERTY_COLUMN, val))
        return self

    def with_region_code_containing(self, val: str):
        self.query.and_filter(contain(_TeaqlFields.REGION_CODE_PROPERTY_COLUMN, val))
        return self

    def with_region_code_not_containing(self, val: str):
        self.query.and_filter(not_contain(_TeaqlFields.REGION_CODE_PROPERTY_COLUMN, val))
        return self

    def with_region_code_starting_with(self, val: str):
        self.query.and_filter(begin_with(_TeaqlFields.REGION_CODE_PROPERTY_COLUMN, val))
        return self

    def with_region_code_not_starting_with(self, val: str):
        self.query.and_filter(not_begin_with(_TeaqlFields.REGION_CODE_PROPERTY_COLUMN, val))
        return self

    def with_region_code_ending_with(self, val: str):
        self.query.and_filter(end_with(_TeaqlFields.REGION_CODE_PROPERTY_COLUMN, val))
        return self

    def with_region_code_not_ending_with(self, val: str):
        self.query.and_filter(not_end_with(_TeaqlFields.REGION_CODE_PROPERTY_COLUMN, val))
        return self

    def with_region_code_sounding_like(self, val: str):
        self.query.and_filter(sound_like(_TeaqlFields.REGION_CODE_PROPERTY_COLUMN, val))
        return self

    def with_region_code_is(self, val: str):
        self.query.and_filter(eq(_TeaqlFields.REGION_CODE_PROPERTY_COLUMN, val))
        return self
    def with_region_code_is_not(self, val):
        self.query.and_filter(ne(_TeaqlFields.REGION_CODE_PROPERTY_COLUMN, val))
        return self

    def with_region_code_in(self, *vals):
        self.query.and_filter(in_list(_TeaqlFields.REGION_CODE_PROPERTY_COLUMN, list(vals)))
        return self

    def with_region_code_not_in(self, *vals):
        self.query.and_filter(not_in_list(_TeaqlFields.REGION_CODE_PROPERTY_COLUMN, list(vals)))
        return self

    def with_region_code_greater_than(self, val):
        self.query.and_filter(gt(_TeaqlFields.REGION_CODE_PROPERTY_COLUMN, val))
        return self

    def with_region_code_greater_than_or_equal_to(self, val):
        self.query.and_filter(gte(_TeaqlFields.REGION_CODE_PROPERTY_COLUMN, val))
        return self

    def with_region_code_less_than(self, val):
        self.query.and_filter(lt(_TeaqlFields.REGION_CODE_PROPERTY_COLUMN, val))
        return self

    def with_region_code_less_than_or_equal_to(self, val):
        self.query.and_filter(lte(_TeaqlFields.REGION_CODE_PROPERTY_COLUMN, val))
        return self

    def with_region_code_between(self, lower, upper):
        self.query.and_filter(between(column(_TeaqlFields.REGION_CODE_PROPERTY_COLUMN), value(lower), value(upper)))
        return self

    def with_region_code_is_known(self):
        self.query.and_filter(is_not_null(column(_TeaqlFields.REGION_CODE_PROPERTY_COLUMN)))
        return self

    def with_region_code_is_unknown(self):
        self.query.and_filter(is_null(column(_TeaqlFields.REGION_CODE_PROPERTY_COLUMN)))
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


    def order_by_region_code_ascending(self):
        self.query.order_by(_TeaqlFields.REGION_CODE_PROPERTY_COLUMN, "asc")
        return self

    def order_by_region_code_descending(self):
        self.query.order_by(_TeaqlFields.REGION_CODE_PROPERTY_COLUMN, "desc")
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
    def group_by_retail_group(self):
        self.query.group_by(_TeaqlFields.RETAIL_GROUP_PROPERTY_COLUMN)
        return self

    def group_by_retail_group_as(self, ret_name: str):
        self.query.group_by(_TeaqlFields.RETAIL_GROUP_PROPERTY_COLUMN)
        self.query.project_expr(ret_name, column(_TeaqlFields.RETAIL_GROUP_PROPERTY_COLUMN))
        return self
    def group_by_region_code(self):
        self.query.group_by(_TeaqlFields.REGION_CODE_PROPERTY_COLUMN)
        return self

    def group_by_region_code_as(self, ret_name: str):
        self.query.group_by(_TeaqlFields.REGION_CODE_PROPERTY_COLUMN)
        self.query.project_expr(ret_name, column(_TeaqlFields.REGION_CODE_PROPERTY_COLUMN))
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
    def select_retail_store_list(self):
        from requests.retail_store_request import RetailStoreRequest
        return self.select_retail_store_list_with(RetailStoreRequest())

    def select_retail_store_list_with(self, child_request):
        self.query.relation_query("retail_store_list", child_request.query,
            QueryOperation("relation-select", "select_retail_store_list_with", relation="retail_store_list"))
        return self
    def have_retail_stores(self):
        from requests.retail_store_request import RetailStoreRequest
        return self.with_retail_store_list_matching(RetailStoreRequest())

    def have_no_retail_stores(self):
        from requests.retail_store_request import RetailStoreRequest
        return self.without_retail_store_list_matching(RetailStoreRequest())

    def with_retail_store_list_matching(self, child_request):
        child_request.query.projection = ["sales_region"]
        self.query.and_filter(in_subquery(column("id"), "RetailStore", child_request.query))
        return self

    def without_retail_store_list_matching(self, child_request):
        child_request.query.projection = ["sales_region"]
        self.query.and_filter(not_in_subquery(column("id"), "RetailStore", child_request.query))
        return self
    def count_retail_stores(self):
        return self.count_retail_stores_as("count_retail_stores")

    def count_retail_stores_as(self, alias: str):
        from requests.retail_store_request import RetailStoreRequest
        self.count_retail_stores_with(alias, RetailStoreRequest())
        self.query.relation_aggregates[-1].operation = QueryOperation(
            "relation-count", "count_retail_stores_as", alias, "retail_store_list")
        return self

    def count_retail_stores_with(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.count_field("id", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("retail_store_list", alias, query, True,
                QueryOperation("relation-count", "count_retail_stores_with", alias, "retail_store_list"))
        )
        return self

    def min_floor_sqm_of_retail_stores(self):
        from requests.retail_store_request import RetailStoreRequest
        return self.min_floor_sqm_of_retail_stores_as(
            "min_floor_sqm_of_retail_stores", RetailStoreRequest())

    def min_floor_sqm_of_retail_stores_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.min("floor_sqm", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("retail_store_list", alias, query, True,
                QueryOperation("aggregate", "min_floor_sqm_of_retail_stores_as", alias, "retail_store_list"))
        )
        return self
    def max_floor_sqm_of_retail_stores(self):
        from requests.retail_store_request import RetailStoreRequest
        return self.max_floor_sqm_of_retail_stores_as(
            "max_floor_sqm_of_retail_stores", RetailStoreRequest())

    def max_floor_sqm_of_retail_stores_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.max("floor_sqm", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("retail_store_list", alias, query, True,
                QueryOperation("aggregate", "max_floor_sqm_of_retail_stores_as", alias, "retail_store_list"))
        )
        return self
    def sum_floor_sqm_of_retail_stores(self):
        from requests.retail_store_request import RetailStoreRequest
        return self.sum_floor_sqm_of_retail_stores_as(
            "sum_floor_sqm_of_retail_stores", RetailStoreRequest())

    def sum_floor_sqm_of_retail_stores_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sum("floor_sqm", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("retail_store_list", alias, query, True,
                QueryOperation("aggregate", "sum_floor_sqm_of_retail_stores_as", alias, "retail_store_list"))
        )
        return self
    def avg_floor_sqm_of_retail_stores(self):
        from requests.retail_store_request import RetailStoreRequest
        return self.avg_floor_sqm_of_retail_stores_as(
            "avg_floor_sqm_of_retail_stores", RetailStoreRequest())

    def avg_floor_sqm_of_retail_stores_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.avg("floor_sqm", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("retail_store_list", alias, query, True,
                QueryOperation("aggregate", "avg_floor_sqm_of_retail_stores_as", alias, "retail_store_list"))
        )
        return self
    def standardDeviation_floor_sqm_of_retail_stores(self):
        from requests.retail_store_request import RetailStoreRequest
        return self.standardDeviation_floor_sqm_of_retail_stores_as(
            "standardDeviation_floor_sqm_of_retail_stores", RetailStoreRequest())

    def standardDeviation_floor_sqm_of_retail_stores_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.standardDeviation("floor_sqm", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("retail_store_list", alias, query, True,
                QueryOperation("aggregate", "standardDeviation_floor_sqm_of_retail_stores_as", alias, "retail_store_list"))
        )
        return self
    def squareRootOfPopulationStandardDeviation_floor_sqm_of_retail_stores(self):
        from requests.retail_store_request import RetailStoreRequest
        return self.squareRootOfPopulationStandardDeviation_floor_sqm_of_retail_stores_as(
            "squareRootOfPopulationStandardDeviation_floor_sqm_of_retail_stores", RetailStoreRequest())

    def squareRootOfPopulationStandardDeviation_floor_sqm_of_retail_stores_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.squareRootOfPopulationStandardDeviation("floor_sqm", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("retail_store_list", alias, query, True,
                QueryOperation("aggregate", "squareRootOfPopulationStandardDeviation_floor_sqm_of_retail_stores_as", alias, "retail_store_list"))
        )
        return self
    def sampleVariance_floor_sqm_of_retail_stores(self):
        from requests.retail_store_request import RetailStoreRequest
        return self.sampleVariance_floor_sqm_of_retail_stores_as(
            "sampleVariance_floor_sqm_of_retail_stores", RetailStoreRequest())

    def sampleVariance_floor_sqm_of_retail_stores_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sampleVariance("floor_sqm", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("retail_store_list", alias, query, True,
                QueryOperation("aggregate", "sampleVariance_floor_sqm_of_retail_stores_as", alias, "retail_store_list"))
        )
        return self
    def samplePopulationVariance_floor_sqm_of_retail_stores(self):
        from requests.retail_store_request import RetailStoreRequest
        return self.samplePopulationVariance_floor_sqm_of_retail_stores_as(
            "samplePopulationVariance_floor_sqm_of_retail_stores", RetailStoreRequest())

    def samplePopulationVariance_floor_sqm_of_retail_stores_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.samplePopulationVariance("floor_sqm", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("retail_store_list", alias, query, True,
                QueryOperation("aggregate", "samplePopulationVariance_floor_sqm_of_retail_stores_as", alias, "retail_store_list"))
        )
        return self
    def stats_from_retail_stores(self, child_request: "RetailStoreRequest"):
        return self.stats_from_retail_stores_as("refinements", child_request)

    def stats_from_retail_stores_as(self, alias: str, child_request: "RetailStoreRequest", single_result: bool = False):
        from requests.retail_store_request import RetailStoreRequest
        if not isinstance(child_request, RetailStoreRequest):
            raise TypeError("Expected RetailStoreRequest for retail_store_list")
        if not hasattr(self.query, "stats_from"):
            raise RuntimeError("Grouped statistics require a runtime with SelectQuery.stats_from")
        self.query.stats_from("retail_store_list", alias, child_request.query, single_result,
            QueryOperation("aggregate", "stats_from_retail_stores_as", alias, "retail_store_list"))
        return self
    def facet_by_retail_group_as(self, name: str, request: QuerySelection,
                                      include_all_facets: bool = True):
        self.query.facet_by(name, _TeaqlFields.RETAIL_GROUP_PROPERTY_COLUMN, request.query, include_all_facets,
            QueryOperation("facet", "facet_by_retail_group_as", name, _TeaqlFields.RETAIL_GROUP_PROPERTY_COLUMN))
        return self


class ExecutableSalesRegionRequest:
    def __init__(self, request):
        self._request = request

    def comment(self, c: str):
        self._request.comment(c)
        return self

    async def new_entity(self, context) -> SalesRegion:
        request = self._request
        QueryIntent(request._comment, request._purpose)
        identity = await context.next_id("SalesRegion")
        entity = context.initialize_entity("SalesRegion", SalesRegion._teaql_from_reserved_id(identity))
        if not isinstance(entity, SalesRegion):
            raise TypeError("entity initializer returned an incompatible SalesRegion")
        return entity

    async def execute_for_result(self, context):
        self = self._request
        req = QueryRequest(self.query, _comment=self._comment, _purpose=self._purpose)
        req = context.prepare_query_request(req)
        service = context.require_resource("dataService")
        return await service.query(context, req)

    async def execute_for_rows(self, context):
        return (await self.execute_for_result(context)).rows

    async def execute_for_list(self, context) -> SmartList[SalesRegion]:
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
            lambda row: SalesRegion._teaql_from_record(_entity_root=EntityRoot(), **row),
            count_operation=operation, count_alias=request._page_count_alias)

    async def execute_for_one(self, context):
        request = deepcopy(self._request)
        request.limit(1)
        entities = await ExecutableSalesRegionRequest(request).execute_for_list(context)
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
            lambda row: SalesRegion._teaql_from_record(_entity_root=EntityRoot(), **row), chunk_size)
