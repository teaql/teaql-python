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
from models.retail_group import _TeaqlFields, RetailGroup
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from requests.sales_region_request import SalesRegionRequest
    from requests.member_account_request import MemberAccountRequest
    from requests.product_category_request import ProductCategoryRequest
    from requests.sales_channel_request import SalesChannelRequest
    from requests.order_status_request import OrderStatusRequest
    from requests.refund_status_request import RefundStatusRequest

class QuerySelection(Protocol):
    query: SelectQuery

class RetailGroupRequest:
    def __init__(self, minimal=False):
        self.query = SelectQuery("RetailGroup")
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
        return ExecutableRetailGroupRequest(self)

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
        self.query.project(_TeaqlFields.ID_PROPERTY_COLUMN, _TeaqlFields.NAME_PROPERTY_COLUMN, _TeaqlFields.CREATE_TIME_PROPERTY_COLUMN, _TeaqlFields.UPDATE_TIME_PROPERTY_COLUMN, _TeaqlFields.VERSION_PROPERTY_COLUMN)
        return self

    def select_id(self):
        self.query.project(_TeaqlFields.ID_PROPERTY_COLUMN)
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
    def select_sales_region_list(self):
        from requests.sales_region_request import SalesRegionRequest
        return self.select_sales_region_list_with(SalesRegionRequest())

    def select_sales_region_list_with(self, child_request):
        self.query.relation_query("sales_region_list", child_request.query,
            QueryOperation("relation-select", "select_sales_region_list_with", relation="sales_region_list"))
        return self
    def select_member_account_list(self):
        from requests.member_account_request import MemberAccountRequest
        return self.select_member_account_list_with(MemberAccountRequest())

    def select_member_account_list_with(self, child_request):
        self.query.relation_query("member_account_list", child_request.query,
            QueryOperation("relation-select", "select_member_account_list_with", relation="member_account_list"))
        return self
    def select_product_category_list(self):
        from requests.product_category_request import ProductCategoryRequest
        return self.select_product_category_list_with(ProductCategoryRequest())

    def select_product_category_list_with(self, child_request):
        self.query.relation_query("product_category_list", child_request.query,
            QueryOperation("relation-select", "select_product_category_list_with", relation="product_category_list"))
        return self
    def select_sales_channel_list(self):
        from requests.sales_channel_request import SalesChannelRequest
        return self.select_sales_channel_list_with(SalesChannelRequest())

    def select_sales_channel_list_with(self, child_request):
        self.query.relation_query("sales_channel_list", child_request.query,
            QueryOperation("relation-select", "select_sales_channel_list_with", relation="sales_channel_list"))
        return self
    def select_order_status_list(self):
        from requests.order_status_request import OrderStatusRequest
        return self.select_order_status_list_with(OrderStatusRequest())

    def select_order_status_list_with(self, child_request):
        self.query.relation_query("order_status_list", child_request.query,
            QueryOperation("relation-select", "select_order_status_list_with", relation="order_status_list"))
        return self
    def select_refund_status_list(self):
        from requests.refund_status_request import RefundStatusRequest
        return self.select_refund_status_list_with(RefundStatusRequest())

    def select_refund_status_list_with(self, child_request):
        self.query.relation_query("refund_status_list", child_request.query,
            QueryOperation("relation-select", "select_refund_status_list_with", relation="refund_status_list"))
        return self
    def have_sales_regions(self):
        from requests.sales_region_request import SalesRegionRequest
        return self.with_sales_region_list_matching(SalesRegionRequest())

    def have_no_sales_regions(self):
        from requests.sales_region_request import SalesRegionRequest
        return self.without_sales_region_list_matching(SalesRegionRequest())

    def with_sales_region_list_matching(self, child_request):
        child_request.query.projection = ["retail_group"]
        self.query.and_filter(in_subquery(column("id"), "SalesRegion", child_request.query))
        return self

    def without_sales_region_list_matching(self, child_request):
        child_request.query.projection = ["retail_group"]
        self.query.and_filter(not_in_subquery(column("id"), "SalesRegion", child_request.query))
        return self
    def have_member_accounts(self):
        from requests.member_account_request import MemberAccountRequest
        return self.with_member_account_list_matching(MemberAccountRequest())

    def have_no_member_accounts(self):
        from requests.member_account_request import MemberAccountRequest
        return self.without_member_account_list_matching(MemberAccountRequest())

    def with_member_account_list_matching(self, child_request):
        child_request.query.projection = ["retail_group"]
        self.query.and_filter(in_subquery(column("id"), "MemberAccount", child_request.query))
        return self

    def without_member_account_list_matching(self, child_request):
        child_request.query.projection = ["retail_group"]
        self.query.and_filter(not_in_subquery(column("id"), "MemberAccount", child_request.query))
        return self
    def have_product_categories(self):
        from requests.product_category_request import ProductCategoryRequest
        return self.with_product_category_list_matching(ProductCategoryRequest())

    def have_no_product_categories(self):
        from requests.product_category_request import ProductCategoryRequest
        return self.without_product_category_list_matching(ProductCategoryRequest())

    def with_product_category_list_matching(self, child_request):
        child_request.query.projection = ["retail_group"]
        self.query.and_filter(in_subquery(column("id"), "ProductCategory", child_request.query))
        return self

    def without_product_category_list_matching(self, child_request):
        child_request.query.projection = ["retail_group"]
        self.query.and_filter(not_in_subquery(column("id"), "ProductCategory", child_request.query))
        return self
    def have_sales_channels(self):
        from requests.sales_channel_request import SalesChannelRequest
        return self.with_sales_channel_list_matching(SalesChannelRequest())

    def have_no_sales_channels(self):
        from requests.sales_channel_request import SalesChannelRequest
        return self.without_sales_channel_list_matching(SalesChannelRequest())

    def with_sales_channel_list_matching(self, child_request):
        child_request.query.projection = ["retail_group"]
        self.query.and_filter(in_subquery(column("id"), "SalesChannel", child_request.query))
        return self

    def without_sales_channel_list_matching(self, child_request):
        child_request.query.projection = ["retail_group"]
        self.query.and_filter(not_in_subquery(column("id"), "SalesChannel", child_request.query))
        return self
    def have_order_statuses(self):
        from requests.order_status_request import OrderStatusRequest
        return self.with_order_status_list_matching(OrderStatusRequest())

    def have_no_order_statuses(self):
        from requests.order_status_request import OrderStatusRequest
        return self.without_order_status_list_matching(OrderStatusRequest())

    def with_order_status_list_matching(self, child_request):
        child_request.query.projection = ["retail_group"]
        self.query.and_filter(in_subquery(column("id"), "OrderStatus", child_request.query))
        return self

    def without_order_status_list_matching(self, child_request):
        child_request.query.projection = ["retail_group"]
        self.query.and_filter(not_in_subquery(column("id"), "OrderStatus", child_request.query))
        return self
    def have_refund_statuses(self):
        from requests.refund_status_request import RefundStatusRequest
        return self.with_refund_status_list_matching(RefundStatusRequest())

    def have_no_refund_statuses(self):
        from requests.refund_status_request import RefundStatusRequest
        return self.without_refund_status_list_matching(RefundStatusRequest())

    def with_refund_status_list_matching(self, child_request):
        child_request.query.projection = ["retail_group"]
        self.query.and_filter(in_subquery(column("id"), "RefundStatus", child_request.query))
        return self

    def without_refund_status_list_matching(self, child_request):
        child_request.query.projection = ["retail_group"]
        self.query.and_filter(not_in_subquery(column("id"), "RefundStatus", child_request.query))
        return self
    def count_sales_regions(self):
        return self.count_sales_regions_as("count_sales_regions")

    def count_sales_regions_as(self, alias: str):
        from requests.sales_region_request import SalesRegionRequest
        self.count_sales_regions_with(alias, SalesRegionRequest())
        self.query.relation_aggregates[-1].operation = QueryOperation(
            "relation-count", "count_sales_regions_as", alias, "sales_region_list")
        return self

    def count_sales_regions_with(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.count_field("id", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_region_list", alias, query, True,
                QueryOperation("relation-count", "count_sales_regions_with", alias, "sales_region_list"))
        )
        return self


    def count_member_accounts(self):
        return self.count_member_accounts_as("count_member_accounts")

    def count_member_accounts_as(self, alias: str):
        from requests.member_account_request import MemberAccountRequest
        self.count_member_accounts_with(alias, MemberAccountRequest())
        self.query.relation_aggregates[-1].operation = QueryOperation(
            "relation-count", "count_member_accounts_as", alias, "member_account_list")
        return self

    def count_member_accounts_with(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.count_field("id", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("member_account_list", alias, query, True,
                QueryOperation("relation-count", "count_member_accounts_with", alias, "member_account_list"))
        )
        return self


    def count_product_categories(self):
        return self.count_product_categories_as("count_product_categories")

    def count_product_categories_as(self, alias: str):
        from requests.product_category_request import ProductCategoryRequest
        self.count_product_categories_with(alias, ProductCategoryRequest())
        self.query.relation_aggregates[-1].operation = QueryOperation(
            "relation-count", "count_product_categories_as", alias, "product_category_list")
        return self

    def count_product_categories_with(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.count_field("id", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("product_category_list", alias, query, True,
                QueryOperation("relation-count", "count_product_categories_with", alias, "product_category_list"))
        )
        return self


    def count_sales_channels(self):
        return self.count_sales_channels_as("count_sales_channels")

    def count_sales_channels_as(self, alias: str):
        from requests.sales_channel_request import SalesChannelRequest
        self.count_sales_channels_with(alias, SalesChannelRequest())
        self.query.relation_aggregates[-1].operation = QueryOperation(
            "relation-count", "count_sales_channels_as", alias, "sales_channel_list")
        return self

    def count_sales_channels_with(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.count_field("id", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_channel_list", alias, query, True,
                QueryOperation("relation-count", "count_sales_channels_with", alias, "sales_channel_list"))
        )
        return self

    def min_display_order_of_sales_channels(self):
        from requests.sales_channel_request import SalesChannelRequest
        return self.min_display_order_of_sales_channels_as(
            "min_display_order_of_sales_channels", SalesChannelRequest())

    def min_display_order_of_sales_channels_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.min("display_order", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_channel_list", alias, query, True,
                QueryOperation("aggregate", "min_display_order_of_sales_channels_as", alias, "sales_channel_list"))
        )
        return self
    def max_display_order_of_sales_channels(self):
        from requests.sales_channel_request import SalesChannelRequest
        return self.max_display_order_of_sales_channels_as(
            "max_display_order_of_sales_channels", SalesChannelRequest())

    def max_display_order_of_sales_channels_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.max("display_order", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_channel_list", alias, query, True,
                QueryOperation("aggregate", "max_display_order_of_sales_channels_as", alias, "sales_channel_list"))
        )
        return self
    def sum_display_order_of_sales_channels(self):
        from requests.sales_channel_request import SalesChannelRequest
        return self.sum_display_order_of_sales_channels_as(
            "sum_display_order_of_sales_channels", SalesChannelRequest())

    def sum_display_order_of_sales_channels_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sum("display_order", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_channel_list", alias, query, True,
                QueryOperation("aggregate", "sum_display_order_of_sales_channels_as", alias, "sales_channel_list"))
        )
        return self
    def avg_display_order_of_sales_channels(self):
        from requests.sales_channel_request import SalesChannelRequest
        return self.avg_display_order_of_sales_channels_as(
            "avg_display_order_of_sales_channels", SalesChannelRequest())

    def avg_display_order_of_sales_channels_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.avg("display_order", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_channel_list", alias, query, True,
                QueryOperation("aggregate", "avg_display_order_of_sales_channels_as", alias, "sales_channel_list"))
        )
        return self
    def standardDeviation_display_order_of_sales_channels(self):
        from requests.sales_channel_request import SalesChannelRequest
        return self.standardDeviation_display_order_of_sales_channels_as(
            "standardDeviation_display_order_of_sales_channels", SalesChannelRequest())

    def standardDeviation_display_order_of_sales_channels_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.standardDeviation("display_order", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_channel_list", alias, query, True,
                QueryOperation("aggregate", "standardDeviation_display_order_of_sales_channels_as", alias, "sales_channel_list"))
        )
        return self
    def squareRootOfPopulationStandardDeviation_display_order_of_sales_channels(self):
        from requests.sales_channel_request import SalesChannelRequest
        return self.squareRootOfPopulationStandardDeviation_display_order_of_sales_channels_as(
            "squareRootOfPopulationStandardDeviation_display_order_of_sales_channels", SalesChannelRequest())

    def squareRootOfPopulationStandardDeviation_display_order_of_sales_channels_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.squareRootOfPopulationStandardDeviation("display_order", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_channel_list", alias, query, True,
                QueryOperation("aggregate", "squareRootOfPopulationStandardDeviation_display_order_of_sales_channels_as", alias, "sales_channel_list"))
        )
        return self
    def sampleVariance_display_order_of_sales_channels(self):
        from requests.sales_channel_request import SalesChannelRequest
        return self.sampleVariance_display_order_of_sales_channels_as(
            "sampleVariance_display_order_of_sales_channels", SalesChannelRequest())

    def sampleVariance_display_order_of_sales_channels_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sampleVariance("display_order", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_channel_list", alias, query, True,
                QueryOperation("aggregate", "sampleVariance_display_order_of_sales_channels_as", alias, "sales_channel_list"))
        )
        return self
    def samplePopulationVariance_display_order_of_sales_channels(self):
        from requests.sales_channel_request import SalesChannelRequest
        return self.samplePopulationVariance_display_order_of_sales_channels_as(
            "samplePopulationVariance_display_order_of_sales_channels", SalesChannelRequest())

    def samplePopulationVariance_display_order_of_sales_channels_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.samplePopulationVariance("display_order", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_channel_list", alias, query, True,
                QueryOperation("aggregate", "samplePopulationVariance_display_order_of_sales_channels_as", alias, "sales_channel_list"))
        )
        return self
    def min_progress_of_sales_channels(self):
        from requests.sales_channel_request import SalesChannelRequest
        return self.min_progress_of_sales_channels_as(
            "min_progress_of_sales_channels", SalesChannelRequest())

    def min_progress_of_sales_channels_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.min("progress", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_channel_list", alias, query, True,
                QueryOperation("aggregate", "min_progress_of_sales_channels_as", alias, "sales_channel_list"))
        )
        return self
    def max_progress_of_sales_channels(self):
        from requests.sales_channel_request import SalesChannelRequest
        return self.max_progress_of_sales_channels_as(
            "max_progress_of_sales_channels", SalesChannelRequest())

    def max_progress_of_sales_channels_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.max("progress", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_channel_list", alias, query, True,
                QueryOperation("aggregate", "max_progress_of_sales_channels_as", alias, "sales_channel_list"))
        )
        return self
    def sum_progress_of_sales_channels(self):
        from requests.sales_channel_request import SalesChannelRequest
        return self.sum_progress_of_sales_channels_as(
            "sum_progress_of_sales_channels", SalesChannelRequest())

    def sum_progress_of_sales_channels_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sum("progress", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_channel_list", alias, query, True,
                QueryOperation("aggregate", "sum_progress_of_sales_channels_as", alias, "sales_channel_list"))
        )
        return self
    def avg_progress_of_sales_channels(self):
        from requests.sales_channel_request import SalesChannelRequest
        return self.avg_progress_of_sales_channels_as(
            "avg_progress_of_sales_channels", SalesChannelRequest())

    def avg_progress_of_sales_channels_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.avg("progress", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_channel_list", alias, query, True,
                QueryOperation("aggregate", "avg_progress_of_sales_channels_as", alias, "sales_channel_list"))
        )
        return self
    def standardDeviation_progress_of_sales_channels(self):
        from requests.sales_channel_request import SalesChannelRequest
        return self.standardDeviation_progress_of_sales_channels_as(
            "standardDeviation_progress_of_sales_channels", SalesChannelRequest())

    def standardDeviation_progress_of_sales_channels_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.standardDeviation("progress", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_channel_list", alias, query, True,
                QueryOperation("aggregate", "standardDeviation_progress_of_sales_channels_as", alias, "sales_channel_list"))
        )
        return self
    def squareRootOfPopulationStandardDeviation_progress_of_sales_channels(self):
        from requests.sales_channel_request import SalesChannelRequest
        return self.squareRootOfPopulationStandardDeviation_progress_of_sales_channels_as(
            "squareRootOfPopulationStandardDeviation_progress_of_sales_channels", SalesChannelRequest())

    def squareRootOfPopulationStandardDeviation_progress_of_sales_channels_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.squareRootOfPopulationStandardDeviation("progress", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_channel_list", alias, query, True,
                QueryOperation("aggregate", "squareRootOfPopulationStandardDeviation_progress_of_sales_channels_as", alias, "sales_channel_list"))
        )
        return self
    def sampleVariance_progress_of_sales_channels(self):
        from requests.sales_channel_request import SalesChannelRequest
        return self.sampleVariance_progress_of_sales_channels_as(
            "sampleVariance_progress_of_sales_channels", SalesChannelRequest())

    def sampleVariance_progress_of_sales_channels_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sampleVariance("progress", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_channel_list", alias, query, True,
                QueryOperation("aggregate", "sampleVariance_progress_of_sales_channels_as", alias, "sales_channel_list"))
        )
        return self
    def samplePopulationVariance_progress_of_sales_channels(self):
        from requests.sales_channel_request import SalesChannelRequest
        return self.samplePopulationVariance_progress_of_sales_channels_as(
            "samplePopulationVariance_progress_of_sales_channels", SalesChannelRequest())

    def samplePopulationVariance_progress_of_sales_channels_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.samplePopulationVariance("progress", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("sales_channel_list", alias, query, True,
                QueryOperation("aggregate", "samplePopulationVariance_progress_of_sales_channels_as", alias, "sales_channel_list"))
        )
        return self
    def count_order_statuses(self):
        return self.count_order_statuses_as("count_order_statuses")

    def count_order_statuses_as(self, alias: str):
        from requests.order_status_request import OrderStatusRequest
        self.count_order_statuses_with(alias, OrderStatusRequest())
        self.query.relation_aggregates[-1].operation = QueryOperation(
            "relation-count", "count_order_statuses_as", alias, "order_status_list")
        return self

    def count_order_statuses_with(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.count_field("id", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("order_status_list", alias, query, True,
                QueryOperation("relation-count", "count_order_statuses_with", alias, "order_status_list"))
        )
        return self

    def min_display_order_of_order_statuses(self):
        from requests.order_status_request import OrderStatusRequest
        return self.min_display_order_of_order_statuses_as(
            "min_display_order_of_order_statuses", OrderStatusRequest())

    def min_display_order_of_order_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.min("display_order", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("order_status_list", alias, query, True,
                QueryOperation("aggregate", "min_display_order_of_order_statuses_as", alias, "order_status_list"))
        )
        return self
    def max_display_order_of_order_statuses(self):
        from requests.order_status_request import OrderStatusRequest
        return self.max_display_order_of_order_statuses_as(
            "max_display_order_of_order_statuses", OrderStatusRequest())

    def max_display_order_of_order_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.max("display_order", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("order_status_list", alias, query, True,
                QueryOperation("aggregate", "max_display_order_of_order_statuses_as", alias, "order_status_list"))
        )
        return self
    def sum_display_order_of_order_statuses(self):
        from requests.order_status_request import OrderStatusRequest
        return self.sum_display_order_of_order_statuses_as(
            "sum_display_order_of_order_statuses", OrderStatusRequest())

    def sum_display_order_of_order_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sum("display_order", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("order_status_list", alias, query, True,
                QueryOperation("aggregate", "sum_display_order_of_order_statuses_as", alias, "order_status_list"))
        )
        return self
    def avg_display_order_of_order_statuses(self):
        from requests.order_status_request import OrderStatusRequest
        return self.avg_display_order_of_order_statuses_as(
            "avg_display_order_of_order_statuses", OrderStatusRequest())

    def avg_display_order_of_order_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.avg("display_order", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("order_status_list", alias, query, True,
                QueryOperation("aggregate", "avg_display_order_of_order_statuses_as", alias, "order_status_list"))
        )
        return self
    def standardDeviation_display_order_of_order_statuses(self):
        from requests.order_status_request import OrderStatusRequest
        return self.standardDeviation_display_order_of_order_statuses_as(
            "standardDeviation_display_order_of_order_statuses", OrderStatusRequest())

    def standardDeviation_display_order_of_order_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.standardDeviation("display_order", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("order_status_list", alias, query, True,
                QueryOperation("aggregate", "standardDeviation_display_order_of_order_statuses_as", alias, "order_status_list"))
        )
        return self
    def squareRootOfPopulationStandardDeviation_display_order_of_order_statuses(self):
        from requests.order_status_request import OrderStatusRequest
        return self.squareRootOfPopulationStandardDeviation_display_order_of_order_statuses_as(
            "squareRootOfPopulationStandardDeviation_display_order_of_order_statuses", OrderStatusRequest())

    def squareRootOfPopulationStandardDeviation_display_order_of_order_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.squareRootOfPopulationStandardDeviation("display_order", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("order_status_list", alias, query, True,
                QueryOperation("aggregate", "squareRootOfPopulationStandardDeviation_display_order_of_order_statuses_as", alias, "order_status_list"))
        )
        return self
    def sampleVariance_display_order_of_order_statuses(self):
        from requests.order_status_request import OrderStatusRequest
        return self.sampleVariance_display_order_of_order_statuses_as(
            "sampleVariance_display_order_of_order_statuses", OrderStatusRequest())

    def sampleVariance_display_order_of_order_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sampleVariance("display_order", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("order_status_list", alias, query, True,
                QueryOperation("aggregate", "sampleVariance_display_order_of_order_statuses_as", alias, "order_status_list"))
        )
        return self
    def samplePopulationVariance_display_order_of_order_statuses(self):
        from requests.order_status_request import OrderStatusRequest
        return self.samplePopulationVariance_display_order_of_order_statuses_as(
            "samplePopulationVariance_display_order_of_order_statuses", OrderStatusRequest())

    def samplePopulationVariance_display_order_of_order_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.samplePopulationVariance("display_order", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("order_status_list", alias, query, True,
                QueryOperation("aggregate", "samplePopulationVariance_display_order_of_order_statuses_as", alias, "order_status_list"))
        )
        return self
    def min_progress_of_order_statuses(self):
        from requests.order_status_request import OrderStatusRequest
        return self.min_progress_of_order_statuses_as(
            "min_progress_of_order_statuses", OrderStatusRequest())

    def min_progress_of_order_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.min("progress", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("order_status_list", alias, query, True,
                QueryOperation("aggregate", "min_progress_of_order_statuses_as", alias, "order_status_list"))
        )
        return self
    def max_progress_of_order_statuses(self):
        from requests.order_status_request import OrderStatusRequest
        return self.max_progress_of_order_statuses_as(
            "max_progress_of_order_statuses", OrderStatusRequest())

    def max_progress_of_order_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.max("progress", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("order_status_list", alias, query, True,
                QueryOperation("aggregate", "max_progress_of_order_statuses_as", alias, "order_status_list"))
        )
        return self
    def sum_progress_of_order_statuses(self):
        from requests.order_status_request import OrderStatusRequest
        return self.sum_progress_of_order_statuses_as(
            "sum_progress_of_order_statuses", OrderStatusRequest())

    def sum_progress_of_order_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sum("progress", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("order_status_list", alias, query, True,
                QueryOperation("aggregate", "sum_progress_of_order_statuses_as", alias, "order_status_list"))
        )
        return self
    def avg_progress_of_order_statuses(self):
        from requests.order_status_request import OrderStatusRequest
        return self.avg_progress_of_order_statuses_as(
            "avg_progress_of_order_statuses", OrderStatusRequest())

    def avg_progress_of_order_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.avg("progress", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("order_status_list", alias, query, True,
                QueryOperation("aggregate", "avg_progress_of_order_statuses_as", alias, "order_status_list"))
        )
        return self
    def standardDeviation_progress_of_order_statuses(self):
        from requests.order_status_request import OrderStatusRequest
        return self.standardDeviation_progress_of_order_statuses_as(
            "standardDeviation_progress_of_order_statuses", OrderStatusRequest())

    def standardDeviation_progress_of_order_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.standardDeviation("progress", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("order_status_list", alias, query, True,
                QueryOperation("aggregate", "standardDeviation_progress_of_order_statuses_as", alias, "order_status_list"))
        )
        return self
    def squareRootOfPopulationStandardDeviation_progress_of_order_statuses(self):
        from requests.order_status_request import OrderStatusRequest
        return self.squareRootOfPopulationStandardDeviation_progress_of_order_statuses_as(
            "squareRootOfPopulationStandardDeviation_progress_of_order_statuses", OrderStatusRequest())

    def squareRootOfPopulationStandardDeviation_progress_of_order_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.squareRootOfPopulationStandardDeviation("progress", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("order_status_list", alias, query, True,
                QueryOperation("aggregate", "squareRootOfPopulationStandardDeviation_progress_of_order_statuses_as", alias, "order_status_list"))
        )
        return self
    def sampleVariance_progress_of_order_statuses(self):
        from requests.order_status_request import OrderStatusRequest
        return self.sampleVariance_progress_of_order_statuses_as(
            "sampleVariance_progress_of_order_statuses", OrderStatusRequest())

    def sampleVariance_progress_of_order_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sampleVariance("progress", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("order_status_list", alias, query, True,
                QueryOperation("aggregate", "sampleVariance_progress_of_order_statuses_as", alias, "order_status_list"))
        )
        return self
    def samplePopulationVariance_progress_of_order_statuses(self):
        from requests.order_status_request import OrderStatusRequest
        return self.samplePopulationVariance_progress_of_order_statuses_as(
            "samplePopulationVariance_progress_of_order_statuses", OrderStatusRequest())

    def samplePopulationVariance_progress_of_order_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.samplePopulationVariance("progress", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("order_status_list", alias, query, True,
                QueryOperation("aggregate", "samplePopulationVariance_progress_of_order_statuses_as", alias, "order_status_list"))
        )
        return self
    def count_refund_statuses(self):
        return self.count_refund_statuses_as("count_refund_statuses")

    def count_refund_statuses_as(self, alias: str):
        from requests.refund_status_request import RefundStatusRequest
        self.count_refund_statuses_with(alias, RefundStatusRequest())
        self.query.relation_aggregates[-1].operation = QueryOperation(
            "relation-count", "count_refund_statuses_as", alias, "refund_status_list")
        return self

    def count_refund_statuses_with(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.count_field("id", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("refund_status_list", alias, query, True,
                QueryOperation("relation-count", "count_refund_statuses_with", alias, "refund_status_list"))
        )
        return self

    def min_display_order_of_refund_statuses(self):
        from requests.refund_status_request import RefundStatusRequest
        return self.min_display_order_of_refund_statuses_as(
            "min_display_order_of_refund_statuses", RefundStatusRequest())

    def min_display_order_of_refund_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.min("display_order", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("refund_status_list", alias, query, True,
                QueryOperation("aggregate", "min_display_order_of_refund_statuses_as", alias, "refund_status_list"))
        )
        return self
    def max_display_order_of_refund_statuses(self):
        from requests.refund_status_request import RefundStatusRequest
        return self.max_display_order_of_refund_statuses_as(
            "max_display_order_of_refund_statuses", RefundStatusRequest())

    def max_display_order_of_refund_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.max("display_order", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("refund_status_list", alias, query, True,
                QueryOperation("aggregate", "max_display_order_of_refund_statuses_as", alias, "refund_status_list"))
        )
        return self
    def sum_display_order_of_refund_statuses(self):
        from requests.refund_status_request import RefundStatusRequest
        return self.sum_display_order_of_refund_statuses_as(
            "sum_display_order_of_refund_statuses", RefundStatusRequest())

    def sum_display_order_of_refund_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sum("display_order", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("refund_status_list", alias, query, True,
                QueryOperation("aggregate", "sum_display_order_of_refund_statuses_as", alias, "refund_status_list"))
        )
        return self
    def avg_display_order_of_refund_statuses(self):
        from requests.refund_status_request import RefundStatusRequest
        return self.avg_display_order_of_refund_statuses_as(
            "avg_display_order_of_refund_statuses", RefundStatusRequest())

    def avg_display_order_of_refund_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.avg("display_order", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("refund_status_list", alias, query, True,
                QueryOperation("aggregate", "avg_display_order_of_refund_statuses_as", alias, "refund_status_list"))
        )
        return self
    def standardDeviation_display_order_of_refund_statuses(self):
        from requests.refund_status_request import RefundStatusRequest
        return self.standardDeviation_display_order_of_refund_statuses_as(
            "standardDeviation_display_order_of_refund_statuses", RefundStatusRequest())

    def standardDeviation_display_order_of_refund_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.standardDeviation("display_order", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("refund_status_list", alias, query, True,
                QueryOperation("aggregate", "standardDeviation_display_order_of_refund_statuses_as", alias, "refund_status_list"))
        )
        return self
    def squareRootOfPopulationStandardDeviation_display_order_of_refund_statuses(self):
        from requests.refund_status_request import RefundStatusRequest
        return self.squareRootOfPopulationStandardDeviation_display_order_of_refund_statuses_as(
            "squareRootOfPopulationStandardDeviation_display_order_of_refund_statuses", RefundStatusRequest())

    def squareRootOfPopulationStandardDeviation_display_order_of_refund_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.squareRootOfPopulationStandardDeviation("display_order", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("refund_status_list", alias, query, True,
                QueryOperation("aggregate", "squareRootOfPopulationStandardDeviation_display_order_of_refund_statuses_as", alias, "refund_status_list"))
        )
        return self
    def sampleVariance_display_order_of_refund_statuses(self):
        from requests.refund_status_request import RefundStatusRequest
        return self.sampleVariance_display_order_of_refund_statuses_as(
            "sampleVariance_display_order_of_refund_statuses", RefundStatusRequest())

    def sampleVariance_display_order_of_refund_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sampleVariance("display_order", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("refund_status_list", alias, query, True,
                QueryOperation("aggregate", "sampleVariance_display_order_of_refund_statuses_as", alias, "refund_status_list"))
        )
        return self
    def samplePopulationVariance_display_order_of_refund_statuses(self):
        from requests.refund_status_request import RefundStatusRequest
        return self.samplePopulationVariance_display_order_of_refund_statuses_as(
            "samplePopulationVariance_display_order_of_refund_statuses", RefundStatusRequest())

    def samplePopulationVariance_display_order_of_refund_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.samplePopulationVariance("display_order", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("refund_status_list", alias, query, True,
                QueryOperation("aggregate", "samplePopulationVariance_display_order_of_refund_statuses_as", alias, "refund_status_list"))
        )
        return self
    def min_progress_of_refund_statuses(self):
        from requests.refund_status_request import RefundStatusRequest
        return self.min_progress_of_refund_statuses_as(
            "min_progress_of_refund_statuses", RefundStatusRequest())

    def min_progress_of_refund_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.min("progress", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("refund_status_list", alias, query, True,
                QueryOperation("aggregate", "min_progress_of_refund_statuses_as", alias, "refund_status_list"))
        )
        return self
    def max_progress_of_refund_statuses(self):
        from requests.refund_status_request import RefundStatusRequest
        return self.max_progress_of_refund_statuses_as(
            "max_progress_of_refund_statuses", RefundStatusRequest())

    def max_progress_of_refund_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.max("progress", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("refund_status_list", alias, query, True,
                QueryOperation("aggregate", "max_progress_of_refund_statuses_as", alias, "refund_status_list"))
        )
        return self
    def sum_progress_of_refund_statuses(self):
        from requests.refund_status_request import RefundStatusRequest
        return self.sum_progress_of_refund_statuses_as(
            "sum_progress_of_refund_statuses", RefundStatusRequest())

    def sum_progress_of_refund_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sum("progress", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("refund_status_list", alias, query, True,
                QueryOperation("aggregate", "sum_progress_of_refund_statuses_as", alias, "refund_status_list"))
        )
        return self
    def avg_progress_of_refund_statuses(self):
        from requests.refund_status_request import RefundStatusRequest
        return self.avg_progress_of_refund_statuses_as(
            "avg_progress_of_refund_statuses", RefundStatusRequest())

    def avg_progress_of_refund_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.avg("progress", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("refund_status_list", alias, query, True,
                QueryOperation("aggregate", "avg_progress_of_refund_statuses_as", alias, "refund_status_list"))
        )
        return self
    def standardDeviation_progress_of_refund_statuses(self):
        from requests.refund_status_request import RefundStatusRequest
        return self.standardDeviation_progress_of_refund_statuses_as(
            "standardDeviation_progress_of_refund_statuses", RefundStatusRequest())

    def standardDeviation_progress_of_refund_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.standardDeviation("progress", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("refund_status_list", alias, query, True,
                QueryOperation("aggregate", "standardDeviation_progress_of_refund_statuses_as", alias, "refund_status_list"))
        )
        return self
    def squareRootOfPopulationStandardDeviation_progress_of_refund_statuses(self):
        from requests.refund_status_request import RefundStatusRequest
        return self.squareRootOfPopulationStandardDeviation_progress_of_refund_statuses_as(
            "squareRootOfPopulationStandardDeviation_progress_of_refund_statuses", RefundStatusRequest())

    def squareRootOfPopulationStandardDeviation_progress_of_refund_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.squareRootOfPopulationStandardDeviation("progress", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("refund_status_list", alias, query, True,
                QueryOperation("aggregate", "squareRootOfPopulationStandardDeviation_progress_of_refund_statuses_as", alias, "refund_status_list"))
        )
        return self
    def sampleVariance_progress_of_refund_statuses(self):
        from requests.refund_status_request import RefundStatusRequest
        return self.sampleVariance_progress_of_refund_statuses_as(
            "sampleVariance_progress_of_refund_statuses", RefundStatusRequest())

    def sampleVariance_progress_of_refund_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.sampleVariance("progress", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("refund_status_list", alias, query, True,
                QueryOperation("aggregate", "sampleVariance_progress_of_refund_statuses_as", alias, "refund_status_list"))
        )
        return self
    def samplePopulationVariance_progress_of_refund_statuses(self):
        from requests.refund_status_request import RefundStatusRequest
        return self.samplePopulationVariance_progress_of_refund_statuses_as(
            "samplePopulationVariance_progress_of_refund_statuses", RefundStatusRequest())

    def samplePopulationVariance_progress_of_refund_statuses_as(self, alias: str, child_request):
        query = deepcopy(child_request.query)
        query.aggregates = []
        query.samplePopulationVariance("progress", alias)
        self.query.relation_aggregates.append(
            RelationAggregate("refund_status_list", alias, query, True,
                QueryOperation("aggregate", "samplePopulationVariance_progress_of_refund_statuses_as", alias, "refund_status_list"))
        )
        return self
    def stats_from_sales_regions(self, child_request: "SalesRegionRequest"):
        return self.stats_from_sales_regions_as("refinements", child_request)

    def stats_from_sales_regions_as(self, alias: str, child_request: "SalesRegionRequest", single_result: bool = False):
        from requests.sales_region_request import SalesRegionRequest
        if not isinstance(child_request, SalesRegionRequest):
            raise TypeError("Expected SalesRegionRequest for sales_region_list")
        if not hasattr(self.query, "stats_from"):
            raise RuntimeError("Grouped statistics require a runtime with SelectQuery.stats_from")
        self.query.stats_from("sales_region_list", alias, child_request.query, single_result,
            QueryOperation("aggregate", "stats_from_sales_regions_as", alias, "sales_region_list"))
        return self
    def stats_from_member_accounts(self, child_request: "MemberAccountRequest"):
        return self.stats_from_member_accounts_as("refinements", child_request)

    def stats_from_member_accounts_as(self, alias: str, child_request: "MemberAccountRequest", single_result: bool = False):
        from requests.member_account_request import MemberAccountRequest
        if not isinstance(child_request, MemberAccountRequest):
            raise TypeError("Expected MemberAccountRequest for member_account_list")
        if not hasattr(self.query, "stats_from"):
            raise RuntimeError("Grouped statistics require a runtime with SelectQuery.stats_from")
        self.query.stats_from("member_account_list", alias, child_request.query, single_result,
            QueryOperation("aggregate", "stats_from_member_accounts_as", alias, "member_account_list"))
        return self
    def stats_from_product_categories(self, child_request: "ProductCategoryRequest"):
        return self.stats_from_product_categories_as("refinements", child_request)

    def stats_from_product_categories_as(self, alias: str, child_request: "ProductCategoryRequest", single_result: bool = False):
        from requests.product_category_request import ProductCategoryRequest
        if not isinstance(child_request, ProductCategoryRequest):
            raise TypeError("Expected ProductCategoryRequest for product_category_list")
        if not hasattr(self.query, "stats_from"):
            raise RuntimeError("Grouped statistics require a runtime with SelectQuery.stats_from")
        self.query.stats_from("product_category_list", alias, child_request.query, single_result,
            QueryOperation("aggregate", "stats_from_product_categories_as", alias, "product_category_list"))
        return self
    def stats_from_sales_channels(self, child_request: "SalesChannelRequest"):
        return self.stats_from_sales_channels_as("refinements", child_request)

    def stats_from_sales_channels_as(self, alias: str, child_request: "SalesChannelRequest", single_result: bool = False):
        from requests.sales_channel_request import SalesChannelRequest
        if not isinstance(child_request, SalesChannelRequest):
            raise TypeError("Expected SalesChannelRequest for sales_channel_list")
        if not hasattr(self.query, "stats_from"):
            raise RuntimeError("Grouped statistics require a runtime with SelectQuery.stats_from")
        self.query.stats_from("sales_channel_list", alias, child_request.query, single_result,
            QueryOperation("aggregate", "stats_from_sales_channels_as", alias, "sales_channel_list"))
        return self
    def stats_from_order_statuses(self, child_request: "OrderStatusRequest"):
        return self.stats_from_order_statuses_as("refinements", child_request)

    def stats_from_order_statuses_as(self, alias: str, child_request: "OrderStatusRequest", single_result: bool = False):
        from requests.order_status_request import OrderStatusRequest
        if not isinstance(child_request, OrderStatusRequest):
            raise TypeError("Expected OrderStatusRequest for order_status_list")
        if not hasattr(self.query, "stats_from"):
            raise RuntimeError("Grouped statistics require a runtime with SelectQuery.stats_from")
        self.query.stats_from("order_status_list", alias, child_request.query, single_result,
            QueryOperation("aggregate", "stats_from_order_statuses_as", alias, "order_status_list"))
        return self
    def stats_from_refund_statuses(self, child_request: "RefundStatusRequest"):
        return self.stats_from_refund_statuses_as("refinements", child_request)

    def stats_from_refund_statuses_as(self, alias: str, child_request: "RefundStatusRequest", single_result: bool = False):
        from requests.refund_status_request import RefundStatusRequest
        if not isinstance(child_request, RefundStatusRequest):
            raise TypeError("Expected RefundStatusRequest for refund_status_list")
        if not hasattr(self.query, "stats_from"):
            raise RuntimeError("Grouped statistics require a runtime with SelectQuery.stats_from")
        self.query.stats_from("refund_status_list", alias, child_request.query, single_result,
            QueryOperation("aggregate", "stats_from_refund_statuses_as", alias, "refund_status_list"))
        return self

class ExecutableRetailGroupRequest:
    def __init__(self, request):
        self._request = request

    def comment(self, c: str):
        self._request.comment(c)
        return self

    async def new_entity(self, context) -> RetailGroup:
        request = self._request
        QueryIntent(request._comment, request._purpose)
        identity = await context.next_id("RetailGroup")
        entity = context.initialize_entity("RetailGroup", RetailGroup._teaql_from_reserved_id(identity))
        if not isinstance(entity, RetailGroup):
            raise TypeError("entity initializer returned an incompatible RetailGroup")
        return entity

    async def execute_for_result(self, context):
        self = self._request
        req = QueryRequest(self.query, _comment=self._comment, _purpose=self._purpose)
        req = context.prepare_query_request(req)
        service = context.require_resource("dataService")
        return await service.query(context, req)

    async def execute_for_rows(self, context):
        return (await self.execute_for_result(context)).rows

    async def execute_for_list(self, context) -> SmartList[RetailGroup]:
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
            lambda row: RetailGroup._teaql_from_record(_entity_root=EntityRoot(), **row),
            count_operation=operation, count_alias=request._page_count_alias)

    async def execute_for_one(self, context):
        request = deepcopy(self._request)
        request.limit(1)
        entities = await ExecutableRetailGroupRequest(request).execute_for_list(context)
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
            lambda row: RetailGroup._teaql_from_record(_entity_root=EntityRoot(), **row), chunk_size)
