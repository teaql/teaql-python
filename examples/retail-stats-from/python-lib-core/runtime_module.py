import asyncio
from datetime import datetime, timezone
from teaql.runtime import CheckResult, ContextFix, ContextEntityRef, JsonFieldNamingProfile, ObjectLocation, RuntimeModule, create_wire_entity_metadata
from teaql.runtime import CheckerPresentationModel
from teaql.core.meta import EntityDescriptor, PropertyDescriptor, RelationDescriptor
from teaql.core.value import DataType
from Q import Q
from teaql.core.value import Value
try:
    from teaql.core.graph import GraphNode
except ImportError:
    class GraphNode:
        def __init__(self, entity):
            self.entity, self.fields = entity, {}
        def set(self, field, value):
            self.fields[field] = value
            return self
from models.retail_group import RetailGroup
from models.sales_region import SalesRegion
from models.retail_store import RetailStore
from models.member_account import MemberAccount
from models.product_category import ProductCategory
from models.stock_item import StockItem
from models.sales_channel import SalesChannel
from models.order_status import OrderStatus
from models.sales_order import SalesOrder
from models.sales_line import SalesLine
from models.refund_status import RefundStatus
from models.return_credit import ReturnCredit

def _teaql_is_null(value):
    return value.is_null() if hasattr(value, "is_null") else value is None

def _teaql_raw(value):
    return value.val if hasattr(value, "val") else value

def _teaql_entity_id(value):
    value = _teaql_raw(value)
    if hasattr(value, "id"):
        return value.id
    if isinstance(value, dict):
        return value.get("id")
    return value

class _RetailGroupChecker:
    def check_and_fix(self, context, record, location, results):
        operation = context.get_resource("fix_operation")
        if operation == "insert":
            ContextFix.apply(context, record, "create_time", "now", [], location_name="create_time")

        if operation == "insert":
            ContextFix.apply(context, record, "update_time", "now", [], location_name="update_time")
        if operation == "update":
            ContextFix.apply(context, record, "update_time", "now", [], location_name="update_time")


        if (operation == "insert" and "name" not in record) or ("name" in record and _teaql_is_null(record["name"])):
            results.append(CheckResult("required", ObjectLocation().property("name")))
        if "name" in record and _teaql_raw(record["name"]) is not None and len(_teaql_raw(record["name"])) > 100:
            results.append(CheckResult("max_length", ObjectLocation().property("name"), _teaql_raw(record["name"]), 100))

        if (operation == "insert" and "create_time" not in record) or ("create_time" in record and _teaql_is_null(record["create_time"])):
            results.append(CheckResult("required", ObjectLocation().property("create_time")))

        if (operation == "insert" and "update_time" not in record) or ("update_time" in record and _teaql_is_null(record["update_time"])):
            results.append(CheckResult("required", ObjectLocation().property("update_time")))



class _SalesRegionChecker:
    def check_and_fix(self, context, record, location, results):
        operation = context.get_resource("fix_operation")
        if operation == "insert":
            ContextFix.apply(context, record, "create_time", "now", [], location_name="create_time")

        if operation == "insert":
            ContextFix.apply(context, record, "update_time", "now", [], location_name="update_time")
        if operation == "update":
            ContextFix.apply(context, record, "update_time", "now", [], location_name="update_time")


        if (operation == "insert" and "retail_group" not in record) or ("retail_group" in record and _teaql_is_null(record["retail_group"])):
            results.append(CheckResult("required", ObjectLocation().property("retail_group")))

        if (operation == "insert" and "region_code" not in record) or ("region_code" in record and _teaql_is_null(record["region_code"])):
            results.append(CheckResult("required", ObjectLocation().property("region_code")))
        if "region_code" in record and _teaql_raw(record["region_code"]) is not None and len(_teaql_raw(record["region_code"])) > 100:
            results.append(CheckResult("max_length", ObjectLocation().property("region_code"), _teaql_raw(record["region_code"]), 100))

        if (operation == "insert" and "name" not in record) or ("name" in record and _teaql_is_null(record["name"])):
            results.append(CheckResult("required", ObjectLocation().property("name")))
        if "name" in record and _teaql_raw(record["name"]) is not None and len(_teaql_raw(record["name"])) > 100:
            results.append(CheckResult("max_length", ObjectLocation().property("name"), _teaql_raw(record["name"]), 100))

        if (operation == "insert" and "create_time" not in record) or ("create_time" in record and _teaql_is_null(record["create_time"])):
            results.append(CheckResult("required", ObjectLocation().property("create_time")))

        if (operation == "insert" and "update_time" not in record) or ("update_time" in record and _teaql_is_null(record["update_time"])):
            results.append(CheckResult("required", ObjectLocation().property("update_time")))



class _RetailStoreChecker:
    def check_and_fix(self, context, record, location, results):
        operation = context.get_resource("fix_operation")
        if operation == "insert":
            ContextFix.apply(context, record, "create_time", "now", [], location_name="create_time")

        if operation == "insert":
            ContextFix.apply(context, record, "update_time", "now", [], location_name="update_time")
        if operation == "update":
            ContextFix.apply(context, record, "update_time", "now", [], location_name="update_time")


        if (operation == "insert" and "sales_region" not in record) or ("sales_region" in record and _teaql_is_null(record["sales_region"])):
            results.append(CheckResult("required", ObjectLocation().property("sales_region")))

        if (operation == "insert" and "store_code" not in record) or ("store_code" in record and _teaql_is_null(record["store_code"])):
            results.append(CheckResult("required", ObjectLocation().property("store_code")))
        if "store_code" in record and _teaql_raw(record["store_code"]) is not None and len(_teaql_raw(record["store_code"])) > 100:
            results.append(CheckResult("max_length", ObjectLocation().property("store_code"), _teaql_raw(record["store_code"]), 100))

        if (operation == "insert" and "name" not in record) or ("name" in record and _teaql_is_null(record["name"])):
            results.append(CheckResult("required", ObjectLocation().property("name")))
        if "name" in record and _teaql_raw(record["name"]) is not None and len(_teaql_raw(record["name"])) > 100:
            results.append(CheckResult("max_length", ObjectLocation().property("name"), _teaql_raw(record["name"]), 100))

        if (operation == "insert" and "floor_sqm" not in record) or ("floor_sqm" in record and _teaql_is_null(record["floor_sqm"])):
            results.append(CheckResult("required", ObjectLocation().property("floor_sqm")))

        if (operation == "insert" and "create_time" not in record) or ("create_time" in record and _teaql_is_null(record["create_time"])):
            results.append(CheckResult("required", ObjectLocation().property("create_time")))

        if (operation == "insert" and "update_time" not in record) or ("update_time" in record and _teaql_is_null(record["update_time"])):
            results.append(CheckResult("required", ObjectLocation().property("update_time")))



class _MemberAccountChecker:
    def check_and_fix(self, context, record, location, results):
        operation = context.get_resource("fix_operation")
        if operation == "insert":
            ContextFix.apply(context, record, "create_time", "now", [], location_name="create_time")

        if operation == "insert":
            ContextFix.apply(context, record, "update_time", "now", [], location_name="update_time")
        if operation == "update":
            ContextFix.apply(context, record, "update_time", "now", [], location_name="update_time")


        if (operation == "insert" and "retail_group" not in record) or ("retail_group" in record and _teaql_is_null(record["retail_group"])):
            results.append(CheckResult("required", ObjectLocation().property("retail_group")))

        if (operation == "insert" and "member_code" not in record) or ("member_code" in record and _teaql_is_null(record["member_code"])):
            results.append(CheckResult("required", ObjectLocation().property("member_code")))
        if "member_code" in record and _teaql_raw(record["member_code"]) is not None and len(_teaql_raw(record["member_code"])) > 100:
            results.append(CheckResult("max_length", ObjectLocation().property("member_code"), _teaql_raw(record["member_code"]), 100))

        if (operation == "insert" and "create_time" not in record) or ("create_time" in record and _teaql_is_null(record["create_time"])):
            results.append(CheckResult("required", ObjectLocation().property("create_time")))

        if (operation == "insert" and "update_time" not in record) or ("update_time" in record and _teaql_is_null(record["update_time"])):
            results.append(CheckResult("required", ObjectLocation().property("update_time")))



class _ProductCategoryChecker:
    def check_and_fix(self, context, record, location, results):
        operation = context.get_resource("fix_operation")
        if operation == "insert":
            ContextFix.apply(context, record, "create_time", "now", [], location_name="create_time")

        if operation == "insert":
            ContextFix.apply(context, record, "update_time", "now", [], location_name="update_time")
        if operation == "update":
            ContextFix.apply(context, record, "update_time", "now", [], location_name="update_time")


        if (operation == "insert" and "retail_group" not in record) or ("retail_group" in record and _teaql_is_null(record["retail_group"])):
            results.append(CheckResult("required", ObjectLocation().property("retail_group")))

        if (operation == "insert" and "name" not in record) or ("name" in record and _teaql_is_null(record["name"])):
            results.append(CheckResult("required", ObjectLocation().property("name")))
        if "name" in record and _teaql_raw(record["name"]) is not None and len(_teaql_raw(record["name"])) > 100:
            results.append(CheckResult("max_length", ObjectLocation().property("name"), _teaql_raw(record["name"]), 100))

        if (operation == "insert" and "category_code" not in record) or ("category_code" in record and _teaql_is_null(record["category_code"])):
            results.append(CheckResult("required", ObjectLocation().property("category_code")))
        if "category_code" in record and _teaql_raw(record["category_code"]) is not None and len(_teaql_raw(record["category_code"])) > 100:
            results.append(CheckResult("max_length", ObjectLocation().property("category_code"), _teaql_raw(record["category_code"]), 100))

        if (operation == "insert" and "create_time" not in record) or ("create_time" in record and _teaql_is_null(record["create_time"])):
            results.append(CheckResult("required", ObjectLocation().property("create_time")))

        if (operation == "insert" and "update_time" not in record) or ("update_time" in record and _teaql_is_null(record["update_time"])):
            results.append(CheckResult("required", ObjectLocation().property("update_time")))



class _StockItemChecker:
    def check_and_fix(self, context, record, location, results):
        operation = context.get_resource("fix_operation")
        if operation == "insert":
            ContextFix.apply(context, record, "create_time", "now", [], location_name="create_time")

        if operation == "insert":
            ContextFix.apply(context, record, "update_time", "now", [], location_name="update_time")
        if operation == "update":
            ContextFix.apply(context, record, "update_time", "now", [], location_name="update_time")


        if (operation == "insert" and "product_category" not in record) or ("product_category" in record and _teaql_is_null(record["product_category"])):
            results.append(CheckResult("required", ObjectLocation().property("product_category")))

        if (operation == "insert" and "sku_code" not in record) or ("sku_code" in record and _teaql_is_null(record["sku_code"])):
            results.append(CheckResult("required", ObjectLocation().property("sku_code")))
        if "sku_code" in record and _teaql_raw(record["sku_code"]) is not None and len(_teaql_raw(record["sku_code"])) > 100:
            results.append(CheckResult("max_length", ObjectLocation().property("sku_code"), _teaql_raw(record["sku_code"]), 100))

        if (operation == "insert" and "name" not in record) or ("name" in record and _teaql_is_null(record["name"])):
            results.append(CheckResult("required", ObjectLocation().property("name")))
        if "name" in record and _teaql_raw(record["name"]) is not None and len(_teaql_raw(record["name"])) > 100:
            results.append(CheckResult("max_length", ObjectLocation().property("name"), _teaql_raw(record["name"]), 100))

        if (operation == "insert" and "create_time" not in record) or ("create_time" in record and _teaql_is_null(record["create_time"])):
            results.append(CheckResult("required", ObjectLocation().property("create_time")))

        if (operation == "insert" and "update_time" not in record) or ("update_time" in record and _teaql_is_null(record["update_time"])):
            results.append(CheckResult("required", ObjectLocation().property("update_time")))



class _SalesChannelChecker:
    def check_and_fix(self, context, record, location, results):
        operation = context.get_resource("fix_operation")
        if (operation == "insert" and "retail_group" not in record) or ("retail_group" in record and _teaql_is_null(record["retail_group"])):
            results.append(CheckResult("required", ObjectLocation().property("retail_group")))


        if (operation == "insert" and "name" not in record) or ("name" in record and _teaql_is_null(record["name"])):
            results.append(CheckResult("required", ObjectLocation().property("name")))
        if "name" in record and _teaql_raw(record["name"]) is not None and len(_teaql_raw(record["name"])) > 100:
            results.append(CheckResult("max_length", ObjectLocation().property("name"), _teaql_raw(record["name"]), 100))

        if (operation == "insert" and "code" not in record) or ("code" in record and _teaql_is_null(record["code"])):
            results.append(CheckResult("required", ObjectLocation().property("code")))
        if "code" in record and _teaql_raw(record["code"]) is not None and len(_teaql_raw(record["code"])) > 100:
            results.append(CheckResult("max_length", ObjectLocation().property("code"), _teaql_raw(record["code"]), 100))

        if (operation == "insert" and "color" not in record) or ("color" in record and _teaql_is_null(record["color"])):
            results.append(CheckResult("required", ObjectLocation().property("color")))
        if "color" in record and _teaql_raw(record["color"]) is not None and len(_teaql_raw(record["color"])) > 100:
            results.append(CheckResult("max_length", ObjectLocation().property("color"), _teaql_raw(record["color"]), 100))

        if (operation == "insert" and "display_order" not in record) or ("display_order" in record and _teaql_is_null(record["display_order"])):
            results.append(CheckResult("required", ObjectLocation().property("display_order")))

        if (operation == "insert" and "progress" not in record) or ("progress" in record and _teaql_is_null(record["progress"])):
            results.append(CheckResult("required", ObjectLocation().property("progress")))



class _OrderStatusChecker:
    def check_and_fix(self, context, record, location, results):
        operation = context.get_resource("fix_operation")
        if (operation == "insert" and "retail_group" not in record) or ("retail_group" in record and _teaql_is_null(record["retail_group"])):
            results.append(CheckResult("required", ObjectLocation().property("retail_group")))


        if (operation == "insert" and "name" not in record) or ("name" in record and _teaql_is_null(record["name"])):
            results.append(CheckResult("required", ObjectLocation().property("name")))
        if "name" in record and _teaql_raw(record["name"]) is not None and len(_teaql_raw(record["name"])) > 100:
            results.append(CheckResult("max_length", ObjectLocation().property("name"), _teaql_raw(record["name"]), 100))

        if (operation == "insert" and "code" not in record) or ("code" in record and _teaql_is_null(record["code"])):
            results.append(CheckResult("required", ObjectLocation().property("code")))
        if "code" in record and _teaql_raw(record["code"]) is not None and len(_teaql_raw(record["code"])) > 100:
            results.append(CheckResult("max_length", ObjectLocation().property("code"), _teaql_raw(record["code"]), 100))

        if (operation == "insert" and "color" not in record) or ("color" in record and _teaql_is_null(record["color"])):
            results.append(CheckResult("required", ObjectLocation().property("color")))
        if "color" in record and _teaql_raw(record["color"]) is not None and len(_teaql_raw(record["color"])) > 100:
            results.append(CheckResult("max_length", ObjectLocation().property("color"), _teaql_raw(record["color"]), 100))

        if (operation == "insert" and "display_order" not in record) or ("display_order" in record and _teaql_is_null(record["display_order"])):
            results.append(CheckResult("required", ObjectLocation().property("display_order")))

        if (operation == "insert" and "progress" not in record) or ("progress" in record and _teaql_is_null(record["progress"])):
            results.append(CheckResult("required", ObjectLocation().property("progress")))



class _SalesOrderChecker:
    def check_and_fix(self, context, record, location, results):
        operation = context.get_resource("fix_operation")
        if operation == "insert":
            ContextFix.apply(context, record, "create_time", "now", [], location_name="create_time")

        if operation == "insert":
            ContextFix.apply(context, record, "update_time", "now", [], location_name="update_time")
        if operation == "update":
            ContextFix.apply(context, record, "update_time", "now", [], location_name="update_time")


        if (operation == "insert" and "retail_store" not in record) or ("retail_store" in record and _teaql_is_null(record["retail_store"])):
            results.append(CheckResult("required", ObjectLocation().property("retail_store")))

        if (operation == "insert" and "member_account" not in record) or ("member_account" in record and _teaql_is_null(record["member_account"])):
            results.append(CheckResult("required", ObjectLocation().property("member_account")))

        if (operation == "insert" and "sales_channel" not in record) or ("sales_channel" in record and _teaql_is_null(record["sales_channel"])):
            results.append(CheckResult("required", ObjectLocation().property("sales_channel")))

        if (operation == "insert" and "order_status" not in record) or ("order_status" in record and _teaql_is_null(record["order_status"])):
            results.append(CheckResult("required", ObjectLocation().property("order_status")))

        if (operation == "insert" and "order_number" not in record) or ("order_number" in record and _teaql_is_null(record["order_number"])):
            results.append(CheckResult("required", ObjectLocation().property("order_number")))
        if "order_number" in record and _teaql_raw(record["order_number"]) is not None and len(_teaql_raw(record["order_number"])) > 100:
            results.append(CheckResult("max_length", ObjectLocation().property("order_number"), _teaql_raw(record["order_number"]), 100))

        if (operation == "insert" and "business_date" not in record) or ("business_date" in record and _teaql_is_null(record["business_date"])):
            results.append(CheckResult("required", ObjectLocation().property("business_date")))

        if (operation == "insert" and "currency_code" not in record) or ("currency_code" in record and _teaql_is_null(record["currency_code"])):
            results.append(CheckResult("required", ObjectLocation().property("currency_code")))
        if "currency_code" in record and _teaql_raw(record["currency_code"]) is not None and len(_teaql_raw(record["currency_code"])) > 100:
            results.append(CheckResult("max_length", ObjectLocation().property("currency_code"), _teaql_raw(record["currency_code"]), 100))

        if (operation == "insert" and "total_minor" not in record) or ("total_minor" in record and _teaql_is_null(record["total_minor"])):
            results.append(CheckResult("required", ObjectLocation().property("total_minor")))

        if (operation == "insert" and "cost_minor" not in record) or ("cost_minor" in record and _teaql_is_null(record["cost_minor"])):
            results.append(CheckResult("required", ObjectLocation().property("cost_minor")))

        if (operation == "insert" and "create_time" not in record) or ("create_time" in record and _teaql_is_null(record["create_time"])):
            results.append(CheckResult("required", ObjectLocation().property("create_time")))

        if (operation == "insert" and "update_time" not in record) or ("update_time" in record and _teaql_is_null(record["update_time"])):
            results.append(CheckResult("required", ObjectLocation().property("update_time")))



class _SalesLineChecker:
    def check_and_fix(self, context, record, location, results):
        operation = context.get_resource("fix_operation")
        if operation == "insert":
            ContextFix.apply(context, record, "create_time", "now", [], location_name="create_time")

        if operation == "insert":
            ContextFix.apply(context, record, "update_time", "now", [], location_name="update_time")
        if operation == "update":
            ContextFix.apply(context, record, "update_time", "now", [], location_name="update_time")


        if (operation == "insert" and "sales_order" not in record) or ("sales_order" in record and _teaql_is_null(record["sales_order"])):
            results.append(CheckResult("required", ObjectLocation().property("sales_order")))

        if (operation == "insert" and "stock_item" not in record) or ("stock_item" in record and _teaql_is_null(record["stock_item"])):
            results.append(CheckResult("required", ObjectLocation().property("stock_item")))

        if (operation == "insert" and "quantity" not in record) or ("quantity" in record and _teaql_is_null(record["quantity"])):
            results.append(CheckResult("required", ObjectLocation().property("quantity")))

        if (operation == "insert" and "unit_price_minor" not in record) or ("unit_price_minor" in record and _teaql_is_null(record["unit_price_minor"])):
            results.append(CheckResult("required", ObjectLocation().property("unit_price_minor")))

        if (operation == "insert" and "discount_minor" not in record) or ("discount_minor" in record and _teaql_is_null(record["discount_minor"])):
            results.append(CheckResult("required", ObjectLocation().property("discount_minor")))

        if (operation == "insert" and "line_amount_minor" not in record) or ("line_amount_minor" in record and _teaql_is_null(record["line_amount_minor"])):
            results.append(CheckResult("required", ObjectLocation().property("line_amount_minor")))

        if (operation == "insert" and "unit_cost_minor" not in record) or ("unit_cost_minor" in record and _teaql_is_null(record["unit_cost_minor"])):
            results.append(CheckResult("required", ObjectLocation().property("unit_cost_minor")))

        if (operation == "insert" and "create_time" not in record) or ("create_time" in record and _teaql_is_null(record["create_time"])):
            results.append(CheckResult("required", ObjectLocation().property("create_time")))

        if (operation == "insert" and "update_time" not in record) or ("update_time" in record and _teaql_is_null(record["update_time"])):
            results.append(CheckResult("required", ObjectLocation().property("update_time")))



class _RefundStatusChecker:
    def check_and_fix(self, context, record, location, results):
        operation = context.get_resource("fix_operation")
        if (operation == "insert" and "retail_group" not in record) or ("retail_group" in record and _teaql_is_null(record["retail_group"])):
            results.append(CheckResult("required", ObjectLocation().property("retail_group")))


        if (operation == "insert" and "name" not in record) or ("name" in record and _teaql_is_null(record["name"])):
            results.append(CheckResult("required", ObjectLocation().property("name")))
        if "name" in record and _teaql_raw(record["name"]) is not None and len(_teaql_raw(record["name"])) > 100:
            results.append(CheckResult("max_length", ObjectLocation().property("name"), _teaql_raw(record["name"]), 100))

        if (operation == "insert" and "code" not in record) or ("code" in record and _teaql_is_null(record["code"])):
            results.append(CheckResult("required", ObjectLocation().property("code")))
        if "code" in record and _teaql_raw(record["code"]) is not None and len(_teaql_raw(record["code"])) > 100:
            results.append(CheckResult("max_length", ObjectLocation().property("code"), _teaql_raw(record["code"]), 100))

        if (operation == "insert" and "color" not in record) or ("color" in record and _teaql_is_null(record["color"])):
            results.append(CheckResult("required", ObjectLocation().property("color")))
        if "color" in record and _teaql_raw(record["color"]) is not None and len(_teaql_raw(record["color"])) > 100:
            results.append(CheckResult("max_length", ObjectLocation().property("color"), _teaql_raw(record["color"]), 100))

        if (operation == "insert" and "display_order" not in record) or ("display_order" in record and _teaql_is_null(record["display_order"])):
            results.append(CheckResult("required", ObjectLocation().property("display_order")))

        if (operation == "insert" and "progress" not in record) or ("progress" in record and _teaql_is_null(record["progress"])):
            results.append(CheckResult("required", ObjectLocation().property("progress")))



class _ReturnCreditChecker:
    def check_and_fix(self, context, record, location, results):
        operation = context.get_resource("fix_operation")
        if operation == "insert":
            ContextFix.apply(context, record, "create_time", "now", [], location_name="create_time")

        if operation == "insert":
            ContextFix.apply(context, record, "update_time", "now", [], location_name="update_time")
        if operation == "update":
            ContextFix.apply(context, record, "update_time", "now", [], location_name="update_time")


        if (operation == "insert" and "sales_line" not in record) or ("sales_line" in record and _teaql_is_null(record["sales_line"])):
            results.append(CheckResult("required", ObjectLocation().property("sales_line")))

        if (operation == "insert" and "refund_status" not in record) or ("refund_status" in record and _teaql_is_null(record["refund_status"])):
            results.append(CheckResult("required", ObjectLocation().property("refund_status")))

        if (operation == "insert" and "credit_number" not in record) or ("credit_number" in record and _teaql_is_null(record["credit_number"])):
            results.append(CheckResult("required", ObjectLocation().property("credit_number")))
        if "credit_number" in record and _teaql_raw(record["credit_number"]) is not None and len(_teaql_raw(record["credit_number"])) > 100:
            results.append(CheckResult("max_length", ObjectLocation().property("credit_number"), _teaql_raw(record["credit_number"]), 100))

        if (operation == "insert" and "credit_date" not in record) or ("credit_date" in record and _teaql_is_null(record["credit_date"])):
            results.append(CheckResult("required", ObjectLocation().property("credit_date")))

        if (operation == "insert" and "returned_units" not in record) or ("returned_units" in record and _teaql_is_null(record["returned_units"])):
            results.append(CheckResult("required", ObjectLocation().property("returned_units")))

        if (operation == "insert" and "refund_minor" not in record) or ("refund_minor" in record and _teaql_is_null(record["refund_minor"])):
            results.append(CheckResult("required", ObjectLocation().property("refund_minor")))

        if (operation == "insert" and "recovered_cost_minor" not in record) or ("recovered_cost_minor" in record and _teaql_is_null(record["recovered_cost_minor"])):
            results.append(CheckResult("required", ObjectLocation().property("recovered_cost_minor")))

        if (operation == "insert" and "create_time" not in record) or ("create_time" in record and _teaql_is_null(record["create_time"])):
            results.append(CheckResult("required", ObjectLocation().property("create_time")))

        if (operation == "insert" and "update_time" not in record) or ("update_time" in record and _teaql_is_null(record["update_time"])):
            results.append(CheckResult("required", ObjectLocation().property("update_time")))



_RetailGroup_DESCRIPTOR = (EntityDescriptor("RetailGroup")
    .audit_mask_fields([])
    .table_name("retail_group_data").property(PropertyDescriptor("id", DataType.I64).column_name("id").log_policy("plain").is_id().required()).property(PropertyDescriptor("name", DataType.Text).column_name("name").log_policy("plain").required()).property(PropertyDescriptor("create_time", DataType.Timestamp).column_name("create_time").log_policy("plain").required().fixed_by_runtime(insert=True).on_create_from_context("now")).property(PropertyDescriptor("update_time", DataType.Timestamp).column_name("update_time").log_policy("plain").required().fixed_by_runtime(insert=True, update=True).on_create_from_context("now").on_update_from_context("now")).property(PropertyDescriptor("version", DataType.I64).column_name("version").log_policy("plain").is_version().required()).relation(RelationDescriptor("sales_region_list", "SalesRegion").local("id").foreign("retail_group").many()).relation(RelationDescriptor("member_account_list", "MemberAccount").local("id").foreign("retail_group").many()).relation(RelationDescriptor("product_category_list", "ProductCategory").local("id").foreign("retail_group").many()).relation(RelationDescriptor("sales_channel_list", "SalesChannel").local("id").foreign("retail_group").many()).relation(RelationDescriptor("order_status_list", "OrderStatus").local("id").foreign("retail_group").many()).relation(RelationDescriptor("refund_status_list", "RefundStatus").local("id").foreign("retail_group").many())
)

_SalesRegion_DESCRIPTOR = (EntityDescriptor("SalesRegion")
    .audit_mask_fields([])
    .table_name("sales_region_data").property(PropertyDescriptor("id", DataType.I64).column_name("id").log_policy("plain").is_id().required()).property(PropertyDescriptor("retail_group", DataType.I64).column_name("retail_group").log_policy("plain").required()).property(PropertyDescriptor("region_code", DataType.Text).column_name("region_code").log_policy("plain").required()).property(PropertyDescriptor("name", DataType.Text).column_name("name").log_policy("plain").required()).property(PropertyDescriptor("create_time", DataType.Timestamp).column_name("create_time").log_policy("plain").required().fixed_by_runtime(insert=True).on_create_from_context("now")).property(PropertyDescriptor("update_time", DataType.Timestamp).column_name("update_time").log_policy("plain").required().fixed_by_runtime(insert=True, update=True).on_create_from_context("now").on_update_from_context("now")).property(PropertyDescriptor("version", DataType.I64).column_name("version").log_policy("plain").is_version().required()).relation(RelationDescriptor("retail_group", "RetailGroup").local("retail_group").foreign("id")).relation(RelationDescriptor("retail_store_list", "RetailStore").local("id").foreign("sales_region").many())
)

_RetailStore_DESCRIPTOR = (EntityDescriptor("RetailStore")
    .audit_mask_fields([])
    .table_name("retail_store_data").property(PropertyDescriptor("id", DataType.I64).column_name("id").log_policy("plain").is_id().required()).property(PropertyDescriptor("sales_region", DataType.I64).column_name("sales_region").log_policy("plain").required()).property(PropertyDescriptor("store_code", DataType.Text).column_name("store_code").log_policy("plain").required()).property(PropertyDescriptor("name", DataType.Text).column_name("name").log_policy("plain").required()).property(PropertyDescriptor("floor_sqm", DataType.I64).column_name("floor_sqm").log_policy("plain").integer32().required()).property(PropertyDescriptor("create_time", DataType.Timestamp).column_name("create_time").log_policy("plain").required().fixed_by_runtime(insert=True).on_create_from_context("now")).property(PropertyDescriptor("update_time", DataType.Timestamp).column_name("update_time").log_policy("plain").required().fixed_by_runtime(insert=True, update=True).on_create_from_context("now").on_update_from_context("now")).property(PropertyDescriptor("version", DataType.I64).column_name("version").log_policy("plain").is_version().required()).relation(RelationDescriptor("sales_region", "SalesRegion").local("sales_region").foreign("id")).relation(RelationDescriptor("sales_order_list", "SalesOrder").local("id").foreign("retail_store").many())
)

_MemberAccount_DESCRIPTOR = (EntityDescriptor("MemberAccount")
    .audit_mask_fields(["member_code"])
    .table_name("member_account_data").property(PropertyDescriptor("id", DataType.I64).column_name("id").log_policy("plain").is_id().required()).property(PropertyDescriptor("retail_group", DataType.I64).column_name("retail_group").log_policy("plain").required()).property(PropertyDescriptor("member_code", DataType.Text).column_name("member_code").log_policy("plain").required()).property(PropertyDescriptor("create_time", DataType.Timestamp).column_name("create_time").log_policy("plain").required().fixed_by_runtime(insert=True).on_create_from_context("now")).property(PropertyDescriptor("update_time", DataType.Timestamp).column_name("update_time").log_policy("plain").required().fixed_by_runtime(insert=True, update=True).on_create_from_context("now").on_update_from_context("now")).property(PropertyDescriptor("version", DataType.I64).column_name("version").log_policy("plain").is_version().required()).relation(RelationDescriptor("retail_group", "RetailGroup").local("retail_group").foreign("id")).relation(RelationDescriptor("sales_order_list", "SalesOrder").local("id").foreign("member_account").many())
)

_ProductCategory_DESCRIPTOR = (EntityDescriptor("ProductCategory")
    .audit_mask_fields([])
    .table_name("product_category_data").property(PropertyDescriptor("id", DataType.I64).column_name("id").log_policy("plain").is_id().required()).property(PropertyDescriptor("retail_group", DataType.I64).column_name("retail_group").log_policy("plain").required()).property(PropertyDescriptor("name", DataType.Text).column_name("name").log_policy("plain").required()).property(PropertyDescriptor("category_code", DataType.Text).column_name("category_code").log_policy("plain").required()).property(PropertyDescriptor("create_time", DataType.Timestamp).column_name("create_time").log_policy("plain").required().fixed_by_runtime(insert=True).on_create_from_context("now")).property(PropertyDescriptor("update_time", DataType.Timestamp).column_name("update_time").log_policy("plain").required().fixed_by_runtime(insert=True, update=True).on_create_from_context("now").on_update_from_context("now")).property(PropertyDescriptor("version", DataType.I64).column_name("version").log_policy("plain").is_version().required()).relation(RelationDescriptor("retail_group", "RetailGroup").local("retail_group").foreign("id")).relation(RelationDescriptor("stock_item_list", "StockItem").local("id").foreign("product_category").many())
)

_StockItem_DESCRIPTOR = (EntityDescriptor("StockItem")
    .audit_mask_fields([])
    .table_name("stock_item_data").property(PropertyDescriptor("id", DataType.I64).column_name("id").log_policy("plain").is_id().required()).property(PropertyDescriptor("product_category", DataType.I64).column_name("product_category").log_policy("plain").required()).property(PropertyDescriptor("sku_code", DataType.Text).column_name("sku_code").log_policy("plain").required()).property(PropertyDescriptor("name", DataType.Text).column_name("name").log_policy("plain").required()).property(PropertyDescriptor("create_time", DataType.Timestamp).column_name("create_time").log_policy("plain").required().fixed_by_runtime(insert=True).on_create_from_context("now")).property(PropertyDescriptor("update_time", DataType.Timestamp).column_name("update_time").log_policy("plain").required().fixed_by_runtime(insert=True, update=True).on_create_from_context("now").on_update_from_context("now")).property(PropertyDescriptor("version", DataType.I64).column_name("version").log_policy("plain").is_version().required()).relation(RelationDescriptor("product_category", "ProductCategory").local("product_category").foreign("id")).relation(RelationDescriptor("sales_line_list", "SalesLine").local("id").foreign("stock_item").many())
)

_SalesChannel_DESCRIPTOR = (EntityDescriptor("SalesChannel")
    .audit_mask_fields([])
    .table_name("sales_channel_data").property(PropertyDescriptor("retail_group", DataType.I64).column_name("retail_group").log_policy("plain").required()).property(PropertyDescriptor("id", DataType.I64).column_name("id").log_policy("plain").is_id().required()).property(PropertyDescriptor("name", DataType.Text).column_name("name").log_policy("plain").required()).property(PropertyDescriptor("code", DataType.Text).column_name("code").log_policy("plain").required()).property(PropertyDescriptor("color", DataType.Text).column_name("color").log_policy("plain").required()).property(PropertyDescriptor("display_order", DataType.Decimal).column_name("display_order").log_policy("plain").required()).property(PropertyDescriptor("progress", DataType.Decimal).column_name("progress").log_policy("plain").required()).property(PropertyDescriptor("version", DataType.I64).column_name("version").log_policy("plain").is_version().required()).relation(RelationDescriptor("retail_group", "RetailGroup").local("retail_group").foreign("id")).relation(RelationDescriptor("sales_order_list", "SalesOrder").local("id").foreign("sales_channel").many())
)

_OrderStatus_DESCRIPTOR = (EntityDescriptor("OrderStatus")
    .audit_mask_fields([])
    .table_name("order_status_data").property(PropertyDescriptor("retail_group", DataType.I64).column_name("retail_group").log_policy("plain").required()).property(PropertyDescriptor("id", DataType.I64).column_name("id").log_policy("plain").is_id().required()).property(PropertyDescriptor("name", DataType.Text).column_name("name").log_policy("plain").required()).property(PropertyDescriptor("code", DataType.Text).column_name("code").log_policy("plain").required()).property(PropertyDescriptor("color", DataType.Text).column_name("color").log_policy("plain").required()).property(PropertyDescriptor("display_order", DataType.Decimal).column_name("display_order").log_policy("plain").required()).property(PropertyDescriptor("progress", DataType.Decimal).column_name("progress").log_policy("plain").required()).property(PropertyDescriptor("version", DataType.I64).column_name("version").log_policy("plain").is_version().required()).relation(RelationDescriptor("retail_group", "RetailGroup").local("retail_group").foreign("id")).relation(RelationDescriptor("sales_order_list", "SalesOrder").local("id").foreign("order_status").many())
)

_SalesOrder_DESCRIPTOR = (EntityDescriptor("SalesOrder")
    .audit_mask_fields([])
    .table_name("sales_order_data").property(PropertyDescriptor("id", DataType.I64).column_name("id").log_policy("plain").is_id().required()).property(PropertyDescriptor("retail_store", DataType.I64).column_name("retail_store").log_policy("plain").required()).property(PropertyDescriptor("member_account", DataType.I64).column_name("member_account").log_policy("plain").required()).property(PropertyDescriptor("sales_channel", DataType.I64).column_name("sales_channel").log_policy("plain").required()).property(PropertyDescriptor("order_status", DataType.I64).column_name("order_status").log_policy("plain").required()).property(PropertyDescriptor("order_number", DataType.Text).column_name("order_number").log_policy("plain").required()).property(PropertyDescriptor("business_date", DataType.Date).column_name("business_date").log_policy("plain").required()).property(PropertyDescriptor("currency_code", DataType.Text).column_name("currency_code").log_policy("plain").required()).property(PropertyDescriptor("total_minor", DataType.I64).column_name("total_minor").log_policy("plain").integer32().required()).property(PropertyDescriptor("cost_minor", DataType.I64).column_name("cost_minor").log_policy("plain").integer32().required()).property(PropertyDescriptor("create_time", DataType.Timestamp).column_name("create_time").log_policy("plain").required().fixed_by_runtime(insert=True).on_create_from_context("now")).property(PropertyDescriptor("update_time", DataType.Timestamp).column_name("update_time").log_policy("plain").required().fixed_by_runtime(insert=True, update=True).on_create_from_context("now").on_update_from_context("now")).property(PropertyDescriptor("version", DataType.I64).column_name("version").log_policy("plain").is_version().required()).relation(RelationDescriptor("retail_store", "RetailStore").local("retail_store").foreign("id")).relation(RelationDescriptor("member_account", "MemberAccount").local("member_account").foreign("id")).relation(RelationDescriptor("sales_channel", "SalesChannel").local("sales_channel").foreign("id")).relation(RelationDescriptor("order_status", "OrderStatus").local("order_status").foreign("id")).relation(RelationDescriptor("sales_line_list", "SalesLine").local("id").foreign("sales_order").many())
)

_SalesLine_DESCRIPTOR = (EntityDescriptor("SalesLine")
    .audit_mask_fields([])
    .table_name("sales_line_data").property(PropertyDescriptor("id", DataType.I64).column_name("id").log_policy("plain").is_id().required()).property(PropertyDescriptor("sales_order", DataType.I64).column_name("sales_order").log_policy("plain").required()).property(PropertyDescriptor("stock_item", DataType.I64).column_name("stock_item").log_policy("plain").required()).property(PropertyDescriptor("quantity", DataType.I64).column_name("quantity").log_policy("plain").integer32().required()).property(PropertyDescriptor("unit_price_minor", DataType.I64).column_name("unit_price_minor").log_policy("plain").integer32().required()).property(PropertyDescriptor("discount_minor", DataType.I64).column_name("discount_minor").log_policy("plain").integer32().required()).property(PropertyDescriptor("line_amount_minor", DataType.I64).column_name("line_amount_minor").log_policy("plain").integer32().required()).property(PropertyDescriptor("unit_cost_minor", DataType.I64).column_name("unit_cost_minor").log_policy("plain").integer32().required()).property(PropertyDescriptor("create_time", DataType.Timestamp).column_name("create_time").log_policy("plain").required().fixed_by_runtime(insert=True).on_create_from_context("now")).property(PropertyDescriptor("update_time", DataType.Timestamp).column_name("update_time").log_policy("plain").required().fixed_by_runtime(insert=True, update=True).on_create_from_context("now").on_update_from_context("now")).property(PropertyDescriptor("version", DataType.I64).column_name("version").log_policy("plain").is_version().required()).relation(RelationDescriptor("sales_order", "SalesOrder").local("sales_order").foreign("id")).relation(RelationDescriptor("stock_item", "StockItem").local("stock_item").foreign("id")).relation(RelationDescriptor("return_credit_list", "ReturnCredit").local("id").foreign("sales_line").many())
)

_RefundStatus_DESCRIPTOR = (EntityDescriptor("RefundStatus")
    .audit_mask_fields([])
    .table_name("refund_status_data").property(PropertyDescriptor("retail_group", DataType.I64).column_name("retail_group").log_policy("plain").required()).property(PropertyDescriptor("id", DataType.I64).column_name("id").log_policy("plain").is_id().required()).property(PropertyDescriptor("name", DataType.Text).column_name("name").log_policy("plain").required()).property(PropertyDescriptor("code", DataType.Text).column_name("code").log_policy("plain").required()).property(PropertyDescriptor("color", DataType.Text).column_name("color").log_policy("plain").required()).property(PropertyDescriptor("display_order", DataType.Decimal).column_name("display_order").log_policy("plain").required()).property(PropertyDescriptor("progress", DataType.Decimal).column_name("progress").log_policy("plain").required()).property(PropertyDescriptor("version", DataType.I64).column_name("version").log_policy("plain").is_version().required()).relation(RelationDescriptor("retail_group", "RetailGroup").local("retail_group").foreign("id")).relation(RelationDescriptor("return_credit_list", "ReturnCredit").local("id").foreign("refund_status").many())
)

_ReturnCredit_DESCRIPTOR = (EntityDescriptor("ReturnCredit")
    .audit_mask_fields([])
    .table_name("return_credit_data").property(PropertyDescriptor("id", DataType.I64).column_name("id").log_policy("plain").is_id().required()).property(PropertyDescriptor("sales_line", DataType.I64).column_name("sales_line").log_policy("plain").required()).property(PropertyDescriptor("refund_status", DataType.I64).column_name("refund_status").log_policy("plain").required()).property(PropertyDescriptor("credit_number", DataType.Text).column_name("credit_number").log_policy("plain").required()).property(PropertyDescriptor("credit_date", DataType.Date).column_name("credit_date").log_policy("plain").required()).property(PropertyDescriptor("returned_units", DataType.I64).column_name("returned_units").log_policy("plain").integer32().required()).property(PropertyDescriptor("refund_minor", DataType.I64).column_name("refund_minor").log_policy("plain").integer32().required()).property(PropertyDescriptor("recovered_cost_minor", DataType.I64).column_name("recovered_cost_minor").log_policy("plain").integer32().required()).property(PropertyDescriptor("create_time", DataType.Timestamp).column_name("create_time").log_policy("plain").required().fixed_by_runtime(insert=True).on_create_from_context("now")).property(PropertyDescriptor("update_time", DataType.Timestamp).column_name("update_time").log_policy("plain").required().fixed_by_runtime(insert=True, update=True).on_create_from_context("now").on_update_from_context("now")).property(PropertyDescriptor("version", DataType.I64).column_name("version").log_policy("plain").is_version().required()).relation(RelationDescriptor("sales_line", "SalesLine").local("sales_line").foreign("id")).relation(RelationDescriptor("refund_status", "RefundStatus").local("refund_status").foreign("id"))
)

async def _ensure_generated_bootstrap_once(context):
    previous_actor = context.user_identifier() if hasattr(context, 'user_identifier') else None
    previous_category = context.get_resource('bootstrapCategory')
    if hasattr(context, 'set_user_identifier'):
        context.set_user_identifier('teaql-generated-bootstrap')
    context.insert_resource('bootstrapCategory', 'runtime-bootstrap')
    try:
        retail_group_1 = await (Q.retail_groups().with_id_is(1).comment('what: locate generated bootstrap entity').purpose('why: idempotent runtime bootstrap').execute_for_one(context))
        if retail_group_1 is None:
            retail_group_1 = await Q.retail_groups().comment('reserve generated bootstrap identity').purpose('create a managed bootstrap entity').new_entity(context)
            retail_group_1.update_id(1)
            retail_group_1.update_name("Summit Retail")
            try:
                await retail_group_1.audit_as('create model root RetailGroup(1)').save(context)
            except Exception as _teaql_create_error:
                for _teaql_attempt in range(5):
                    retail_group_1 = await (Q.retail_groups().with_id_is(1).comment('what: recover concurrent bootstrap').purpose('why: make generated bootstrap idempotent').execute_for_one(context))
                    if retail_group_1 is not None:
                        break
                    if _teaql_attempt < 4:
                        await asyncio.sleep((_teaql_attempt + 1) * 0.01)
                if retail_group_1 is None:
                    raise _teaql_create_error
        context.with_active_root(ContextEntityRef("RetailGroup", 1))
        sales_channel_1001 = await (Q.sales_channels().with_id_is(1001).comment('what: locate generated bootstrap entity').purpose('why: idempotent runtime bootstrap').execute_for_one(context))
        if sales_channel_1001 is None:
            sales_channel_1001 = await Q.sales_channels().comment('reserve generated bootstrap identity').purpose('create a managed bootstrap entity').new_entity(context)
            sales_channel_1001.update_id(1001)
            sales_channel_1001.update_retail_group(RetailGroup.refer(1))
            sales_channel_1001.update_name("Online")
            sales_channel_1001.update_code("ONLINE")
            sales_channel_1001.update_color("#156A78")
            sales_channel_1001.update_display_order(1)
            sales_channel_1001.update_progress(0)
            try:
                await sales_channel_1001.audit_as('create model constant SalesChannel(1001)').save(context)
            except Exception as _teaql_create_error:
                for _teaql_attempt in range(5):
                    sales_channel_1001 = await (Q.sales_channels().with_id_is(1001).comment('what: recover concurrent bootstrap').purpose('why: make generated bootstrap idempotent').execute_for_one(context))
                    if sales_channel_1001 is not None:
                        break
                    if _teaql_attempt < 4:
                        await asyncio.sleep((_teaql_attempt + 1) * 0.01)
                if sales_channel_1001 is None:
                    raise _teaql_create_error
        _teaql_changed = False
        if sales_channel_1001.retailGroup != 1:
            sales_channel_1001.update_retail_group(RetailGroup.refer(1))
            _teaql_changed = True
        if sales_channel_1001.name != "Online":
            sales_channel_1001.update_name("Online")
            _teaql_changed = True
        if sales_channel_1001.code != "ONLINE":
            sales_channel_1001.update_code("ONLINE")
            _teaql_changed = True
        if sales_channel_1001.color != "#156A78":
            sales_channel_1001.update_color("#156A78")
            _teaql_changed = True
        if sales_channel_1001.displayOrder != 1:
            sales_channel_1001.update_display_order(1)
            _teaql_changed = True
        if sales_channel_1001.progress != 0:
            sales_channel_1001.update_progress(0)
            _teaql_changed = True
        if _teaql_changed:
            await sales_channel_1001.audit_as('reconcile model constant SalesChannel(1001)').save(context)
        sales_channel_1002 = await (Q.sales_channels().with_id_is(1002).comment('what: locate generated bootstrap entity').purpose('why: idempotent runtime bootstrap').execute_for_one(context))
        if sales_channel_1002 is None:
            sales_channel_1002 = await Q.sales_channels().comment('reserve generated bootstrap identity').purpose('create a managed bootstrap entity').new_entity(context)
            sales_channel_1002.update_id(1002)
            sales_channel_1002.update_retail_group(RetailGroup.refer(1))
            sales_channel_1002.update_name("Counter")
            sales_channel_1002.update_code("COUNTER")
            sales_channel_1002.update_color("#B75F28")
            sales_channel_1002.update_display_order(2)
            sales_channel_1002.update_progress(0)
            try:
                await sales_channel_1002.audit_as('create model constant SalesChannel(1002)').save(context)
            except Exception as _teaql_create_error:
                for _teaql_attempt in range(5):
                    sales_channel_1002 = await (Q.sales_channels().with_id_is(1002).comment('what: recover concurrent bootstrap').purpose('why: make generated bootstrap idempotent').execute_for_one(context))
                    if sales_channel_1002 is not None:
                        break
                    if _teaql_attempt < 4:
                        await asyncio.sleep((_teaql_attempt + 1) * 0.01)
                if sales_channel_1002 is None:
                    raise _teaql_create_error
        _teaql_changed = False
        if sales_channel_1002.retailGroup != 1:
            sales_channel_1002.update_retail_group(RetailGroup.refer(1))
            _teaql_changed = True
        if sales_channel_1002.name != "Counter":
            sales_channel_1002.update_name("Counter")
            _teaql_changed = True
        if sales_channel_1002.code != "COUNTER":
            sales_channel_1002.update_code("COUNTER")
            _teaql_changed = True
        if sales_channel_1002.color != "#B75F28":
            sales_channel_1002.update_color("#B75F28")
            _teaql_changed = True
        if sales_channel_1002.displayOrder != 2:
            sales_channel_1002.update_display_order(2)
            _teaql_changed = True
        if sales_channel_1002.progress != 0:
            sales_channel_1002.update_progress(0)
            _teaql_changed = True
        if _teaql_changed:
            await sales_channel_1002.audit_as('reconcile model constant SalesChannel(1002)').save(context)
        order_status_1001 = await (Q.order_statuses().with_id_is(1001).comment('what: locate generated bootstrap entity').purpose('why: idempotent runtime bootstrap').execute_for_one(context))
        if order_status_1001 is None:
            order_status_1001 = await Q.order_statuses().comment('reserve generated bootstrap identity').purpose('create a managed bootstrap entity').new_entity(context)
            order_status_1001.update_id(1001)
            order_status_1001.update_retail_group(RetailGroup.refer(1))
            order_status_1001.update_name("Draft")
            order_status_1001.update_code("DRAFT")
            order_status_1001.update_color("#687386")
            order_status_1001.update_display_order(1)
            order_status_1001.update_progress(0)
            try:
                await order_status_1001.audit_as('create model constant OrderStatus(1001)').save(context)
            except Exception as _teaql_create_error:
                for _teaql_attempt in range(5):
                    order_status_1001 = await (Q.order_statuses().with_id_is(1001).comment('what: recover concurrent bootstrap').purpose('why: make generated bootstrap idempotent').execute_for_one(context))
                    if order_status_1001 is not None:
                        break
                    if _teaql_attempt < 4:
                        await asyncio.sleep((_teaql_attempt + 1) * 0.01)
                if order_status_1001 is None:
                    raise _teaql_create_error
        _teaql_changed = False
        if order_status_1001.retailGroup != 1:
            order_status_1001.update_retail_group(RetailGroup.refer(1))
            _teaql_changed = True
        if order_status_1001.name != "Draft":
            order_status_1001.update_name("Draft")
            _teaql_changed = True
        if order_status_1001.code != "DRAFT":
            order_status_1001.update_code("DRAFT")
            _teaql_changed = True
        if order_status_1001.color != "#687386":
            order_status_1001.update_color("#687386")
            _teaql_changed = True
        if order_status_1001.displayOrder != 1:
            order_status_1001.update_display_order(1)
            _teaql_changed = True
        if order_status_1001.progress != 0:
            order_status_1001.update_progress(0)
            _teaql_changed = True
        if _teaql_changed:
            await order_status_1001.audit_as('reconcile model constant OrderStatus(1001)').save(context)
        order_status_1002 = await (Q.order_statuses().with_id_is(1002).comment('what: locate generated bootstrap entity').purpose('why: idempotent runtime bootstrap').execute_for_one(context))
        if order_status_1002 is None:
            order_status_1002 = await Q.order_statuses().comment('reserve generated bootstrap identity').purpose('create a managed bootstrap entity').new_entity(context)
            order_status_1002.update_id(1002)
            order_status_1002.update_retail_group(RetailGroup.refer(1))
            order_status_1002.update_name("Confirmed")
            order_status_1002.update_code("CONFIRMED")
            order_status_1002.update_color("#415DC5")
            order_status_1002.update_display_order(2)
            order_status_1002.update_progress(50)
            try:
                await order_status_1002.audit_as('create model constant OrderStatus(1002)').save(context)
            except Exception as _teaql_create_error:
                for _teaql_attempt in range(5):
                    order_status_1002 = await (Q.order_statuses().with_id_is(1002).comment('what: recover concurrent bootstrap').purpose('why: make generated bootstrap idempotent').execute_for_one(context))
                    if order_status_1002 is not None:
                        break
                    if _teaql_attempt < 4:
                        await asyncio.sleep((_teaql_attempt + 1) * 0.01)
                if order_status_1002 is None:
                    raise _teaql_create_error
        _teaql_changed = False
        if order_status_1002.retailGroup != 1:
            order_status_1002.update_retail_group(RetailGroup.refer(1))
            _teaql_changed = True
        if order_status_1002.name != "Confirmed":
            order_status_1002.update_name("Confirmed")
            _teaql_changed = True
        if order_status_1002.code != "CONFIRMED":
            order_status_1002.update_code("CONFIRMED")
            _teaql_changed = True
        if order_status_1002.color != "#415DC5":
            order_status_1002.update_color("#415DC5")
            _teaql_changed = True
        if order_status_1002.displayOrder != 2:
            order_status_1002.update_display_order(2)
            _teaql_changed = True
        if order_status_1002.progress != 50:
            order_status_1002.update_progress(50)
            _teaql_changed = True
        if _teaql_changed:
            await order_status_1002.audit_as('reconcile model constant OrderStatus(1002)').save(context)
        order_status_1003 = await (Q.order_statuses().with_id_is(1003).comment('what: locate generated bootstrap entity').purpose('why: idempotent runtime bootstrap').execute_for_one(context))
        if order_status_1003 is None:
            order_status_1003 = await Q.order_statuses().comment('reserve generated bootstrap identity').purpose('create a managed bootstrap entity').new_entity(context)
            order_status_1003.update_id(1003)
            order_status_1003.update_retail_group(RetailGroup.refer(1))
            order_status_1003.update_name("Paid")
            order_status_1003.update_code("PAID")
            order_status_1003.update_color("#11744E")
            order_status_1003.update_display_order(3)
            order_status_1003.update_progress(100)
            try:
                await order_status_1003.audit_as('create model constant OrderStatus(1003)').save(context)
            except Exception as _teaql_create_error:
                for _teaql_attempt in range(5):
                    order_status_1003 = await (Q.order_statuses().with_id_is(1003).comment('what: recover concurrent bootstrap').purpose('why: make generated bootstrap idempotent').execute_for_one(context))
                    if order_status_1003 is not None:
                        break
                    if _teaql_attempt < 4:
                        await asyncio.sleep((_teaql_attempt + 1) * 0.01)
                if order_status_1003 is None:
                    raise _teaql_create_error
        _teaql_changed = False
        if order_status_1003.retailGroup != 1:
            order_status_1003.update_retail_group(RetailGroup.refer(1))
            _teaql_changed = True
        if order_status_1003.name != "Paid":
            order_status_1003.update_name("Paid")
            _teaql_changed = True
        if order_status_1003.code != "PAID":
            order_status_1003.update_code("PAID")
            _teaql_changed = True
        if order_status_1003.color != "#11744E":
            order_status_1003.update_color("#11744E")
            _teaql_changed = True
        if order_status_1003.displayOrder != 3:
            order_status_1003.update_display_order(3)
            _teaql_changed = True
        if order_status_1003.progress != 100:
            order_status_1003.update_progress(100)
            _teaql_changed = True
        if _teaql_changed:
            await order_status_1003.audit_as('reconcile model constant OrderStatus(1003)').save(context)
        order_status_1004 = await (Q.order_statuses().with_id_is(1004).comment('what: locate generated bootstrap entity').purpose('why: idempotent runtime bootstrap').execute_for_one(context))
        if order_status_1004 is None:
            order_status_1004 = await Q.order_statuses().comment('reserve generated bootstrap identity').purpose('create a managed bootstrap entity').new_entity(context)
            order_status_1004.update_id(1004)
            order_status_1004.update_retail_group(RetailGroup.refer(1))
            order_status_1004.update_name("Cancelled")
            order_status_1004.update_code("CANCELLED")
            order_status_1004.update_color("#A04B36")
            order_status_1004.update_display_order(4)
            order_status_1004.update_progress(0)
            try:
                await order_status_1004.audit_as('create model constant OrderStatus(1004)').save(context)
            except Exception as _teaql_create_error:
                for _teaql_attempt in range(5):
                    order_status_1004 = await (Q.order_statuses().with_id_is(1004).comment('what: recover concurrent bootstrap').purpose('why: make generated bootstrap idempotent').execute_for_one(context))
                    if order_status_1004 is not None:
                        break
                    if _teaql_attempt < 4:
                        await asyncio.sleep((_teaql_attempt + 1) * 0.01)
                if order_status_1004 is None:
                    raise _teaql_create_error
        _teaql_changed = False
        if order_status_1004.retailGroup != 1:
            order_status_1004.update_retail_group(RetailGroup.refer(1))
            _teaql_changed = True
        if order_status_1004.name != "Cancelled":
            order_status_1004.update_name("Cancelled")
            _teaql_changed = True
        if order_status_1004.code != "CANCELLED":
            order_status_1004.update_code("CANCELLED")
            _teaql_changed = True
        if order_status_1004.color != "#A04B36":
            order_status_1004.update_color("#A04B36")
            _teaql_changed = True
        if order_status_1004.displayOrder != 4:
            order_status_1004.update_display_order(4)
            _teaql_changed = True
        if order_status_1004.progress != 0:
            order_status_1004.update_progress(0)
            _teaql_changed = True
        if _teaql_changed:
            await order_status_1004.audit_as('reconcile model constant OrderStatus(1004)').save(context)
        refund_status_1001 = await (Q.refund_statuses().with_id_is(1001).comment('what: locate generated bootstrap entity').purpose('why: idempotent runtime bootstrap').execute_for_one(context))
        if refund_status_1001 is None:
            refund_status_1001 = await Q.refund_statuses().comment('reserve generated bootstrap identity').purpose('create a managed bootstrap entity').new_entity(context)
            refund_status_1001.update_id(1001)
            refund_status_1001.update_retail_group(RetailGroup.refer(1))
            refund_status_1001.update_name("Requested")
            refund_status_1001.update_code("REQUESTED")
            refund_status_1001.update_color("#687386")
            refund_status_1001.update_display_order(1)
            refund_status_1001.update_progress(0)
            try:
                await refund_status_1001.audit_as('create model constant RefundStatus(1001)').save(context)
            except Exception as _teaql_create_error:
                for _teaql_attempt in range(5):
                    refund_status_1001 = await (Q.refund_statuses().with_id_is(1001).comment('what: recover concurrent bootstrap').purpose('why: make generated bootstrap idempotent').execute_for_one(context))
                    if refund_status_1001 is not None:
                        break
                    if _teaql_attempt < 4:
                        await asyncio.sleep((_teaql_attempt + 1) * 0.01)
                if refund_status_1001 is None:
                    raise _teaql_create_error
        _teaql_changed = False
        if refund_status_1001.retailGroup != 1:
            refund_status_1001.update_retail_group(RetailGroup.refer(1))
            _teaql_changed = True
        if refund_status_1001.name != "Requested":
            refund_status_1001.update_name("Requested")
            _teaql_changed = True
        if refund_status_1001.code != "REQUESTED":
            refund_status_1001.update_code("REQUESTED")
            _teaql_changed = True
        if refund_status_1001.color != "#687386":
            refund_status_1001.update_color("#687386")
            _teaql_changed = True
        if refund_status_1001.displayOrder != 1:
            refund_status_1001.update_display_order(1)
            _teaql_changed = True
        if refund_status_1001.progress != 0:
            refund_status_1001.update_progress(0)
            _teaql_changed = True
        if _teaql_changed:
            await refund_status_1001.audit_as('reconcile model constant RefundStatus(1001)').save(context)
        refund_status_1002 = await (Q.refund_statuses().with_id_is(1002).comment('what: locate generated bootstrap entity').purpose('why: idempotent runtime bootstrap').execute_for_one(context))
        if refund_status_1002 is None:
            refund_status_1002 = await Q.refund_statuses().comment('reserve generated bootstrap identity').purpose('create a managed bootstrap entity').new_entity(context)
            refund_status_1002.update_id(1002)
            refund_status_1002.update_retail_group(RetailGroup.refer(1))
            refund_status_1002.update_name("Settled")
            refund_status_1002.update_code("SETTLED")
            refund_status_1002.update_color("#11744E")
            refund_status_1002.update_display_order(2)
            refund_status_1002.update_progress(100)
            try:
                await refund_status_1002.audit_as('create model constant RefundStatus(1002)').save(context)
            except Exception as _teaql_create_error:
                for _teaql_attempt in range(5):
                    refund_status_1002 = await (Q.refund_statuses().with_id_is(1002).comment('what: recover concurrent bootstrap').purpose('why: make generated bootstrap idempotent').execute_for_one(context))
                    if refund_status_1002 is not None:
                        break
                    if _teaql_attempt < 4:
                        await asyncio.sleep((_teaql_attempt + 1) * 0.01)
                if refund_status_1002 is None:
                    raise _teaql_create_error
        _teaql_changed = False
        if refund_status_1002.retailGroup != 1:
            refund_status_1002.update_retail_group(RetailGroup.refer(1))
            _teaql_changed = True
        if refund_status_1002.name != "Settled":
            refund_status_1002.update_name("Settled")
            _teaql_changed = True
        if refund_status_1002.code != "SETTLED":
            refund_status_1002.update_code("SETTLED")
            _teaql_changed = True
        if refund_status_1002.color != "#11744E":
            refund_status_1002.update_color("#11744E")
            _teaql_changed = True
        if refund_status_1002.displayOrder != 2:
            refund_status_1002.update_display_order(2)
            _teaql_changed = True
        if refund_status_1002.progress != 100:
            refund_status_1002.update_progress(100)
            _teaql_changed = True
        if _teaql_changed:
            await refund_status_1002.audit_as('reconcile model constant RefundStatus(1002)').save(context)
        refund_status_1003 = await (Q.refund_statuses().with_id_is(1003).comment('what: locate generated bootstrap entity').purpose('why: idempotent runtime bootstrap').execute_for_one(context))
        if refund_status_1003 is None:
            refund_status_1003 = await Q.refund_statuses().comment('reserve generated bootstrap identity').purpose('create a managed bootstrap entity').new_entity(context)
            refund_status_1003.update_id(1003)
            refund_status_1003.update_retail_group(RetailGroup.refer(1))
            refund_status_1003.update_name("Rejected")
            refund_status_1003.update_code("REJECTED")
            refund_status_1003.update_color("#A04B36")
            refund_status_1003.update_display_order(3)
            refund_status_1003.update_progress(0)
            try:
                await refund_status_1003.audit_as('create model constant RefundStatus(1003)').save(context)
            except Exception as _teaql_create_error:
                for _teaql_attempt in range(5):
                    refund_status_1003 = await (Q.refund_statuses().with_id_is(1003).comment('what: recover concurrent bootstrap').purpose('why: make generated bootstrap idempotent').execute_for_one(context))
                    if refund_status_1003 is not None:
                        break
                    if _teaql_attempt < 4:
                        await asyncio.sleep((_teaql_attempt + 1) * 0.01)
                if refund_status_1003 is None:
                    raise _teaql_create_error
        _teaql_changed = False
        if refund_status_1003.retailGroup != 1:
            refund_status_1003.update_retail_group(RetailGroup.refer(1))
            _teaql_changed = True
        if refund_status_1003.name != "Rejected":
            refund_status_1003.update_name("Rejected")
            _teaql_changed = True
        if refund_status_1003.code != "REJECTED":
            refund_status_1003.update_code("REJECTED")
            _teaql_changed = True
        if refund_status_1003.color != "#A04B36":
            refund_status_1003.update_color("#A04B36")
            _teaql_changed = True
        if refund_status_1003.displayOrder != 3:
            refund_status_1003.update_display_order(3)
            _teaql_changed = True
        if refund_status_1003.progress != 0:
            refund_status_1003.update_progress(0)
            _teaql_changed = True
        if _teaql_changed:
            await refund_status_1003.audit_as('reconcile model constant RefundStatus(1003)').save(context)
    finally:
        if hasattr(context, 'set_user_identifier'):
            context.set_user_identifier(previous_actor)
        context.insert_resource('bootstrapCategory', previous_category)

async def _ensure_generated_bootstrap(context):
    for _teaql_attempt in range(5):
        try:
            await _ensure_generated_bootstrap_once(context)
            return
        except Exception:
            if _teaql_attempt == 4:
                raise
            await asyncio.sleep((_teaql_attempt + 1) * 0.01)


# Passive generated manifest. Call ensure_schema() separately and explicitly.
_CHECKER_PRESENTATION = CheckerPresentationModel.from_json("{\"schema\":\"teaql.checker-model/v1\",\"revision\":\"sha256:6b0a3c5861f021904a5f426b0fc5ddc65ca7b5c2ad340b452a03f9500211aab9\",\"entities\":{\"MemberAccount\":{\"labels\":{\"en\":\"Member Account\"},\"fields\":[{\"name\":\"create_time\",\"labels\":{\"en\":\"create time\"},\"aliases\":[\"CreateTime\",\"createTime\"]},{\"name\":\"id\",\"labels\":{\"en\":\"id\"},\"aliases\":[\"Id\"]},{\"name\":\"member_code\",\"labels\":{\"en\":\"member code\"},\"aliases\":[\"MemberCode\",\"memberCode\"]},{\"name\":\"retail_group\",\"targetType\":\"RetailGroup\",\"labels\":{\"en\":\"Retail Group\"},\"aliases\":[\"RetailGroup\",\"retailGroup\"]},{\"name\":\"sales_order_list\",\"targetType\":\"SalesOrder\",\"labels\":{\"en\":\"Sales Order\"},\"aliases\":[\"SalesOrderList\",\"salesOrderList\"]},{\"name\":\"update_time\",\"labels\":{\"en\":\"update time\"},\"aliases\":[\"UpdateTime\",\"updateTime\"]},{\"name\":\"version\",\"labels\":{\"en\":\"version\"},\"aliases\":[\"Version\"]}]},\"OrderStatus\":{\"labels\":{\"en\":\"Order Status\"},\"fields\":[{\"name\":\"code\",\"labels\":{\"en\":\"code\"},\"aliases\":[\"Code\"]},{\"name\":\"color\",\"labels\":{\"en\":\"color\"},\"aliases\":[\"Color\"]},{\"name\":\"display_order\",\"labels\":{\"en\":\"display order\"},\"aliases\":[\"DisplayOrder\",\"displayOrder\"]},{\"name\":\"id\",\"labels\":{\"en\":\"id\"},\"aliases\":[\"Id\"]},{\"name\":\"name\",\"labels\":{\"en\":\"name\"},\"aliases\":[\"Name\"]},{\"name\":\"progress\",\"labels\":{\"en\":\"progress\"},\"aliases\":[\"Progress\"]},{\"name\":\"retail_group\",\"targetType\":\"RetailGroup\",\"labels\":{\"en\":\"Retail Group\"},\"aliases\":[\"RetailGroup\",\"retailGroup\"]},{\"name\":\"sales_order_list\",\"targetType\":\"SalesOrder\",\"labels\":{\"en\":\"Sales Order\"},\"aliases\":[\"SalesOrderList\",\"salesOrderList\"]},{\"name\":\"version\",\"labels\":{\"en\":\"version\"},\"aliases\":[\"Version\"]}]},\"ProductCategory\":{\"labels\":{\"en\":\"Product Category\"},\"fields\":[{\"name\":\"category_code\",\"labels\":{\"en\":\"category code\"},\"aliases\":[\"CategoryCode\",\"categoryCode\"]},{\"name\":\"create_time\",\"labels\":{\"en\":\"create time\"},\"aliases\":[\"CreateTime\",\"createTime\"]},{\"name\":\"id\",\"labels\":{\"en\":\"id\"},\"aliases\":[\"Id\"]},{\"name\":\"name\",\"labels\":{\"en\":\"name\"},\"aliases\":[\"Name\"]},{\"name\":\"retail_group\",\"targetType\":\"RetailGroup\",\"labels\":{\"en\":\"Retail Group\"},\"aliases\":[\"RetailGroup\",\"retailGroup\"]},{\"name\":\"stock_item_list\",\"targetType\":\"StockItem\",\"labels\":{\"en\":\"Stock Item\"},\"aliases\":[\"StockItemList\",\"stockItemList\"]},{\"name\":\"update_time\",\"labels\":{\"en\":\"update time\"},\"aliases\":[\"UpdateTime\",\"updateTime\"]},{\"name\":\"version\",\"labels\":{\"en\":\"version\"},\"aliases\":[\"Version\"]}]},\"RefundStatus\":{\"labels\":{\"en\":\"Refund Status\"},\"fields\":[{\"name\":\"code\",\"labels\":{\"en\":\"code\"},\"aliases\":[\"Code\"]},{\"name\":\"color\",\"labels\":{\"en\":\"color\"},\"aliases\":[\"Color\"]},{\"name\":\"display_order\",\"labels\":{\"en\":\"display order\"},\"aliases\":[\"DisplayOrder\",\"displayOrder\"]},{\"name\":\"id\",\"labels\":{\"en\":\"id\"},\"aliases\":[\"Id\"]},{\"name\":\"name\",\"labels\":{\"en\":\"name\"},\"aliases\":[\"Name\"]},{\"name\":\"progress\",\"labels\":{\"en\":\"progress\"},\"aliases\":[\"Progress\"]},{\"name\":\"retail_group\",\"targetType\":\"RetailGroup\",\"labels\":{\"en\":\"Retail Group\"},\"aliases\":[\"RetailGroup\",\"retailGroup\"]},{\"name\":\"return_credit_list\",\"targetType\":\"ReturnCredit\",\"labels\":{\"en\":\"Return Credit\"},\"aliases\":[\"ReturnCreditList\",\"returnCreditList\"]},{\"name\":\"version\",\"labels\":{\"en\":\"version\"},\"aliases\":[\"Version\"]}]},\"RetailGroup\":{\"labels\":{\"en\":\"Retail Group\"},\"fields\":[{\"name\":\"create_time\",\"labels\":{\"en\":\"create time\"},\"aliases\":[\"CreateTime\",\"createTime\"]},{\"name\":\"id\",\"labels\":{\"en\":\"id\"},\"aliases\":[\"Id\"]},{\"name\":\"member_account_list\",\"targetType\":\"MemberAccount\",\"labels\":{\"en\":\"Member Account\"},\"aliases\":[\"MemberAccountList\",\"memberAccountList\"]},{\"name\":\"name\",\"labels\":{\"en\":\"name\"},\"aliases\":[\"Name\"]},{\"name\":\"order_status_list\",\"targetType\":\"OrderStatus\",\"labels\":{\"en\":\"Order Status\"},\"aliases\":[\"OrderStatusList\",\"orderStatusList\"]},{\"name\":\"product_category_list\",\"targetType\":\"ProductCategory\",\"labels\":{\"en\":\"Product Category\"},\"aliases\":[\"ProductCategoryList\",\"productCategoryList\"]},{\"name\":\"refund_status_list\",\"targetType\":\"RefundStatus\",\"labels\":{\"en\":\"Refund Status\"},\"aliases\":[\"RefundStatusList\",\"refundStatusList\"]},{\"name\":\"sales_channel_list\",\"targetType\":\"SalesChannel\",\"labels\":{\"en\":\"Sales Channel\"},\"aliases\":[\"SalesChannelList\",\"salesChannelList\"]},{\"name\":\"sales_region_list\",\"targetType\":\"SalesRegion\",\"labels\":{\"en\":\"Sales Region\"},\"aliases\":[\"SalesRegionList\",\"salesRegionList\"]},{\"name\":\"update_time\",\"labels\":{\"en\":\"update time\"},\"aliases\":[\"UpdateTime\",\"updateTime\"]},{\"name\":\"version\",\"labels\":{\"en\":\"version\"},\"aliases\":[\"Version\"]}]},\"RetailStore\":{\"labels\":{\"en\":\"Retail Store\"},\"fields\":[{\"name\":\"create_time\",\"labels\":{\"en\":\"create time\"},\"aliases\":[\"CreateTime\",\"createTime\"]},{\"name\":\"floor_sqm\",\"labels\":{\"en\":\"floor sqm\"},\"aliases\":[\"FloorSqm\",\"floorSqm\"]},{\"name\":\"id\",\"labels\":{\"en\":\"id\"},\"aliases\":[\"Id\"]},{\"name\":\"name\",\"labels\":{\"en\":\"name\"},\"aliases\":[\"Name\"]},{\"name\":\"sales_order_list\",\"targetType\":\"SalesOrder\",\"labels\":{\"en\":\"Sales Order\"},\"aliases\":[\"SalesOrderList\",\"salesOrderList\"]},{\"name\":\"sales_region\",\"targetType\":\"SalesRegion\",\"labels\":{\"en\":\"Sales Region\"},\"aliases\":[\"SalesRegion\",\"salesRegion\"]},{\"name\":\"store_code\",\"labels\":{\"en\":\"store code\"},\"aliases\":[\"StoreCode\",\"storeCode\"]},{\"name\":\"update_time\",\"labels\":{\"en\":\"update time\"},\"aliases\":[\"UpdateTime\",\"updateTime\"]},{\"name\":\"version\",\"labels\":{\"en\":\"version\"},\"aliases\":[\"Version\"]}]},\"ReturnCredit\":{\"labels\":{\"en\":\"Return Credit\"},\"fields\":[{\"name\":\"create_time\",\"labels\":{\"en\":\"create time\"},\"aliases\":[\"CreateTime\",\"createTime\"]},{\"name\":\"credit_date\",\"labels\":{\"en\":\"credit date\"},\"aliases\":[\"CreditDate\",\"creditDate\"]},{\"name\":\"credit_number\",\"labels\":{\"en\":\"credit number\"},\"aliases\":[\"CreditNumber\",\"creditNumber\"]},{\"name\":\"id\",\"labels\":{\"en\":\"id\"},\"aliases\":[\"Id\"]},{\"name\":\"recovered_cost_minor\",\"labels\":{\"en\":\"recovered cost minor\"},\"aliases\":[\"RecoveredCostMinor\",\"recoveredCostMinor\"]},{\"name\":\"refund_minor\",\"labels\":{\"en\":\"refund minor\"},\"aliases\":[\"RefundMinor\",\"refundMinor\"]},{\"name\":\"refund_status\",\"targetType\":\"RefundStatus\",\"labels\":{\"en\":\"Refund Status\"},\"aliases\":[\"RefundStatus\",\"refundStatus\"]},{\"name\":\"returned_units\",\"labels\":{\"en\":\"returned units\"},\"aliases\":[\"ReturnedUnits\",\"returnedUnits\"]},{\"name\":\"sales_line\",\"targetType\":\"SalesLine\",\"labels\":{\"en\":\"Sales Line\"},\"aliases\":[\"SalesLine\",\"salesLine\"]},{\"name\":\"update_time\",\"labels\":{\"en\":\"update time\"},\"aliases\":[\"UpdateTime\",\"updateTime\"]},{\"name\":\"version\",\"labels\":{\"en\":\"version\"},\"aliases\":[\"Version\"]}]},\"SalesChannel\":{\"labels\":{\"en\":\"Sales Channel\"},\"fields\":[{\"name\":\"code\",\"labels\":{\"en\":\"code\"},\"aliases\":[\"Code\"]},{\"name\":\"color\",\"labels\":{\"en\":\"color\"},\"aliases\":[\"Color\"]},{\"name\":\"display_order\",\"labels\":{\"en\":\"display order\"},\"aliases\":[\"DisplayOrder\",\"displayOrder\"]},{\"name\":\"id\",\"labels\":{\"en\":\"id\"},\"aliases\":[\"Id\"]},{\"name\":\"name\",\"labels\":{\"en\":\"name\"},\"aliases\":[\"Name\"]},{\"name\":\"progress\",\"labels\":{\"en\":\"progress\"},\"aliases\":[\"Progress\"]},{\"name\":\"retail_group\",\"targetType\":\"RetailGroup\",\"labels\":{\"en\":\"Retail Group\"},\"aliases\":[\"RetailGroup\",\"retailGroup\"]},{\"name\":\"sales_order_list\",\"targetType\":\"SalesOrder\",\"labels\":{\"en\":\"Sales Order\"},\"aliases\":[\"SalesOrderList\",\"salesOrderList\"]},{\"name\":\"version\",\"labels\":{\"en\":\"version\"},\"aliases\":[\"Version\"]}]},\"SalesLine\":{\"labels\":{\"en\":\"Sales Line\"},\"fields\":[{\"name\":\"create_time\",\"labels\":{\"en\":\"create time\"},\"aliases\":[\"CreateTime\",\"createTime\"]},{\"name\":\"discount_minor\",\"labels\":{\"en\":\"discount minor\"},\"aliases\":[\"DiscountMinor\",\"discountMinor\"]},{\"name\":\"id\",\"labels\":{\"en\":\"id\"},\"aliases\":[\"Id\"]},{\"name\":\"line_amount_minor\",\"labels\":{\"en\":\"line amount minor\"},\"aliases\":[\"LineAmountMinor\",\"lineAmountMinor\"]},{\"name\":\"quantity\",\"labels\":{\"en\":\"quantity\"},\"aliases\":[\"Quantity\"]},{\"name\":\"return_credit_list\",\"targetType\":\"ReturnCredit\",\"labels\":{\"en\":\"Return Credit\"},\"aliases\":[\"ReturnCreditList\",\"returnCreditList\"]},{\"name\":\"sales_order\",\"targetType\":\"SalesOrder\",\"labels\":{\"en\":\"Sales Order\"},\"aliases\":[\"SalesOrder\",\"salesOrder\"]},{\"name\":\"stock_item\",\"targetType\":\"StockItem\",\"labels\":{\"en\":\"Stock Item\"},\"aliases\":[\"StockItem\",\"stockItem\"]},{\"name\":\"unit_cost_minor\",\"labels\":{\"en\":\"unit cost minor\"},\"aliases\":[\"UnitCostMinor\",\"unitCostMinor\"]},{\"name\":\"unit_price_minor\",\"labels\":{\"en\":\"unit price minor\"},\"aliases\":[\"UnitPriceMinor\",\"unitPriceMinor\"]},{\"name\":\"update_time\",\"labels\":{\"en\":\"update time\"},\"aliases\":[\"UpdateTime\",\"updateTime\"]},{\"name\":\"version\",\"labels\":{\"en\":\"version\"},\"aliases\":[\"Version\"]}]},\"SalesOrder\":{\"labels\":{\"en\":\"Sales Order\"},\"fields\":[{\"name\":\"business_date\",\"labels\":{\"en\":\"business date\"},\"aliases\":[\"BusinessDate\",\"businessDate\"]},{\"name\":\"cost_minor\",\"labels\":{\"en\":\"cost minor\"},\"aliases\":[\"CostMinor\",\"costMinor\"]},{\"name\":\"create_time\",\"labels\":{\"en\":\"create time\"},\"aliases\":[\"CreateTime\",\"createTime\"]},{\"name\":\"currency_code\",\"labels\":{\"en\":\"currency code\"},\"aliases\":[\"CurrencyCode\",\"currencyCode\"]},{\"name\":\"id\",\"labels\":{\"en\":\"id\"},\"aliases\":[\"Id\"]},{\"name\":\"member_account\",\"targetType\":\"MemberAccount\",\"labels\":{\"en\":\"Member Account\"},\"aliases\":[\"MemberAccount\",\"memberAccount\"]},{\"name\":\"order_number\",\"labels\":{\"en\":\"order number\"},\"aliases\":[\"OrderNumber\",\"orderNumber\"]},{\"name\":\"order_status\",\"targetType\":\"OrderStatus\",\"labels\":{\"en\":\"Order Status\"},\"aliases\":[\"OrderStatus\",\"orderStatus\"]},{\"name\":\"retail_store\",\"targetType\":\"RetailStore\",\"labels\":{\"en\":\"Retail Store\"},\"aliases\":[\"RetailStore\",\"retailStore\"]},{\"name\":\"sales_channel\",\"targetType\":\"SalesChannel\",\"labels\":{\"en\":\"Sales Channel\"},\"aliases\":[\"SalesChannel\",\"salesChannel\"]},{\"name\":\"sales_line_list\",\"targetType\":\"SalesLine\",\"labels\":{\"en\":\"Sales Line\"},\"aliases\":[\"SalesLineList\",\"salesLineList\"]},{\"name\":\"total_minor\",\"labels\":{\"en\":\"total minor\"},\"aliases\":[\"TotalMinor\",\"totalMinor\"]},{\"name\":\"update_time\",\"labels\":{\"en\":\"update time\"},\"aliases\":[\"UpdateTime\",\"updateTime\"]},{\"name\":\"version\",\"labels\":{\"en\":\"version\"},\"aliases\":[\"Version\"]}]},\"SalesRegion\":{\"labels\":{\"en\":\"Sales Region\"},\"fields\":[{\"name\":\"create_time\",\"labels\":{\"en\":\"create time\"},\"aliases\":[\"CreateTime\",\"createTime\"]},{\"name\":\"id\",\"labels\":{\"en\":\"id\"},\"aliases\":[\"Id\"]},{\"name\":\"name\",\"labels\":{\"en\":\"name\"},\"aliases\":[\"Name\"]},{\"name\":\"region_code\",\"labels\":{\"en\":\"region code\"},\"aliases\":[\"RegionCode\",\"regionCode\"]},{\"name\":\"retail_group\",\"targetType\":\"RetailGroup\",\"labels\":{\"en\":\"Retail Group\"},\"aliases\":[\"RetailGroup\",\"retailGroup\"]},{\"name\":\"retail_store_list\",\"targetType\":\"RetailStore\",\"labels\":{\"en\":\"Retail Store\"},\"aliases\":[\"RetailStoreList\",\"retailStoreList\"]},{\"name\":\"update_time\",\"labels\":{\"en\":\"update time\"},\"aliases\":[\"UpdateTime\",\"updateTime\"]},{\"name\":\"version\",\"labels\":{\"en\":\"version\"},\"aliases\":[\"Version\"]}]},\"StockItem\":{\"labels\":{\"en\":\"Stock Item\"},\"fields\":[{\"name\":\"create_time\",\"labels\":{\"en\":\"create time\"},\"aliases\":[\"CreateTime\",\"createTime\"]},{\"name\":\"id\",\"labels\":{\"en\":\"id\"},\"aliases\":[\"Id\"]},{\"name\":\"name\",\"labels\":{\"en\":\"name\"},\"aliases\":[\"Name\"]},{\"name\":\"product_category\",\"targetType\":\"ProductCategory\",\"labels\":{\"en\":\"Product Category\"},\"aliases\":[\"ProductCategory\",\"productCategory\"]},{\"name\":\"sales_line_list\",\"targetType\":\"SalesLine\",\"labels\":{\"en\":\"Sales Line\"},\"aliases\":[\"SalesLineList\",\"salesLineList\"]},{\"name\":\"sku_code\",\"labels\":{\"en\":\"sku code\"},\"aliases\":[\"SkuCode\",\"skuCode\"]},{\"name\":\"update_time\",\"labels\":{\"en\":\"update time\"},\"aliases\":[\"UpdateTime\",\"updateTime\"]},{\"name\":\"version\",\"labels\":{\"en\":\"version\"},\"aliases\":[\"Version\"]}]}}}")
GENERATED_RUNTIME_MODULE = (RuntimeModule().entity(RetailGroup)
    .schema_entity(_RetailGroup_DESCRIPTOR)
    .checker("RetailGroup", _RetailGroupChecker())
    .wire_metadata("RetailGroup", create_wire_entity_metadata("RetailGroup", ["id", "name", "create_time", "update_time", "version"], JsonFieldNamingProfile.parse("camelCase"), {"id": ["id"], "name": ["name"], "create_time": ["create_time"], "update_time": ["update_time"], "version": ["version"]})).entity(SalesRegion)
    .schema_entity(_SalesRegion_DESCRIPTOR)
    .checker("SalesRegion", _SalesRegionChecker())
    .wire_metadata("SalesRegion", create_wire_entity_metadata("SalesRegion", ["id", "retail_group", "region_code", "name", "create_time", "update_time", "version"], JsonFieldNamingProfile.parse("camelCase"), {"id": ["id"], "retail_group": ["retail_group"], "region_code": ["region_code"], "name": ["name"], "create_time": ["create_time"], "update_time": ["update_time"], "version": ["version"]})).entity(RetailStore)
    .schema_entity(_RetailStore_DESCRIPTOR)
    .checker("RetailStore", _RetailStoreChecker())
    .wire_metadata("RetailStore", create_wire_entity_metadata("RetailStore", ["id", "sales_region", "store_code", "name", "floor_sqm", "create_time", "update_time", "version"], JsonFieldNamingProfile.parse("camelCase"), {"id": ["id"], "sales_region": ["sales_region"], "store_code": ["store_code"], "name": ["name"], "floor_sqm": ["floor_sqm"], "create_time": ["create_time"], "update_time": ["update_time"], "version": ["version"]})).entity(MemberAccount)
    .schema_entity(_MemberAccount_DESCRIPTOR)
    .checker("MemberAccount", _MemberAccountChecker())
    .wire_metadata("MemberAccount", create_wire_entity_metadata("MemberAccount", ["id", "retail_group", "member_code", "create_time", "update_time", "version"], JsonFieldNamingProfile.parse("camelCase"), {"id": ["id"], "retail_group": ["retail_group"], "member_code": ["member_code"], "create_time": ["create_time"], "update_time": ["update_time"], "version": ["version"]})).entity(ProductCategory)
    .schema_entity(_ProductCategory_DESCRIPTOR)
    .checker("ProductCategory", _ProductCategoryChecker())
    .wire_metadata("ProductCategory", create_wire_entity_metadata("ProductCategory", ["id", "retail_group", "name", "category_code", "create_time", "update_time", "version"], JsonFieldNamingProfile.parse("camelCase"), {"id": ["id"], "retail_group": ["retail_group"], "name": ["name"], "category_code": ["category_code"], "create_time": ["create_time"], "update_time": ["update_time"], "version": ["version"]})).entity(StockItem)
    .schema_entity(_StockItem_DESCRIPTOR)
    .checker("StockItem", _StockItemChecker())
    .wire_metadata("StockItem", create_wire_entity_metadata("StockItem", ["id", "product_category", "sku_code", "name", "create_time", "update_time", "version"], JsonFieldNamingProfile.parse("camelCase"), {"id": ["id"], "product_category": ["product_category"], "sku_code": ["sku_code"], "name": ["name"], "create_time": ["create_time"], "update_time": ["update_time"], "version": ["version"]})).entity(SalesChannel)
    .schema_entity(_SalesChannel_DESCRIPTOR)
    .checker("SalesChannel", _SalesChannelChecker())
    .wire_metadata("SalesChannel", create_wire_entity_metadata("SalesChannel", ["retail_group", "id", "name", "code", "color", "display_order", "progress", "version"], JsonFieldNamingProfile.parse("camelCase"), {"retail_group": ["retail_group"], "id": ["id"], "name": ["name"], "code": ["code"], "color": ["color"], "display_order": ["display_order"], "progress": ["progress"], "version": ["version"]})).entity(OrderStatus)
    .schema_entity(_OrderStatus_DESCRIPTOR)
    .checker("OrderStatus", _OrderStatusChecker())
    .wire_metadata("OrderStatus", create_wire_entity_metadata("OrderStatus", ["retail_group", "id", "name", "code", "color", "display_order", "progress", "version"], JsonFieldNamingProfile.parse("camelCase"), {"retail_group": ["retail_group"], "id": ["id"], "name": ["name"], "code": ["code"], "color": ["color"], "display_order": ["display_order"], "progress": ["progress"], "version": ["version"]})).entity(SalesOrder)
    .schema_entity(_SalesOrder_DESCRIPTOR)
    .checker("SalesOrder", _SalesOrderChecker())
    .wire_metadata("SalesOrder", create_wire_entity_metadata("SalesOrder", ["id", "retail_store", "member_account", "sales_channel", "order_status", "order_number", "business_date", "currency_code", "total_minor", "cost_minor", "create_time", "update_time", "version"], JsonFieldNamingProfile.parse("camelCase"), {"id": ["id"], "retail_store": ["retail_store"], "member_account": ["member_account"], "sales_channel": ["sales_channel"], "order_status": ["order_status"], "order_number": ["order_number"], "business_date": ["business_date"], "currency_code": ["currency_code"], "total_minor": ["total_minor"], "cost_minor": ["cost_minor"], "create_time": ["create_time"], "update_time": ["update_time"], "version": ["version"]})).entity(SalesLine)
    .schema_entity(_SalesLine_DESCRIPTOR)
    .checker("SalesLine", _SalesLineChecker())
    .wire_metadata("SalesLine", create_wire_entity_metadata("SalesLine", ["id", "sales_order", "stock_item", "quantity", "unit_price_minor", "discount_minor", "line_amount_minor", "unit_cost_minor", "create_time", "update_time", "version"], JsonFieldNamingProfile.parse("camelCase"), {"id": ["id"], "sales_order": ["sales_order"], "stock_item": ["stock_item"], "quantity": ["quantity"], "unit_price_minor": ["unit_price_minor"], "discount_minor": ["discount_minor"], "line_amount_minor": ["line_amount_minor"], "unit_cost_minor": ["unit_cost_minor"], "create_time": ["create_time"], "update_time": ["update_time"], "version": ["version"]})).entity(RefundStatus)
    .schema_entity(_RefundStatus_DESCRIPTOR)
    .checker("RefundStatus", _RefundStatusChecker())
    .wire_metadata("RefundStatus", create_wire_entity_metadata("RefundStatus", ["retail_group", "id", "name", "code", "color", "display_order", "progress", "version"], JsonFieldNamingProfile.parse("camelCase"), {"retail_group": ["retail_group"], "id": ["id"], "name": ["name"], "code": ["code"], "color": ["color"], "display_order": ["display_order"], "progress": ["progress"], "version": ["version"]})).entity(ReturnCredit)
    .schema_entity(_ReturnCredit_DESCRIPTOR)
    .checker("ReturnCredit", _ReturnCreditChecker())
    .wire_metadata("ReturnCredit", create_wire_entity_metadata("ReturnCredit", ["id", "sales_line", "refund_status", "credit_number", "credit_date", "returned_units", "refund_minor", "recovered_cost_minor", "create_time", "update_time", "version"], JsonFieldNamingProfile.parse("camelCase"), {"id": ["id"], "sales_line": ["sales_line"], "refund_status": ["refund_status"], "credit_number": ["credit_number"], "credit_date": ["credit_date"], "returned_units": ["returned_units"], "refund_minor": ["refund_minor"], "recovered_cost_minor": ["recovered_cost_minor"], "create_time": ["create_time"], "update_time": ["update_time"], "version": ["version"]}))
    .checker_presentation(_CHECKER_PRESENTATION)
    .generated_bootstrap(_ensure_generated_bootstrap)
)