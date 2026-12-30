from teaql.runtime import ExpressionPath, JsonFieldNamingProfile, TeaQLNotLoadedError


class ValueExpression:
    def __init__(self, value=None, error=None):
        self._value = value
        self._error = error

    def eval(self):
        if self._error is not None:
            raise self._error.terminal("eval()")
        return self._value

    def or_if_null(self, fallback):
        if self._error is not None:
            raise self._error.terminal("or_if_null(<fallback>)")
        return fallback if self._value is None else self._value


class EntityExpression:
    def __init__(self, value, root=None, path=None, error=None):
        self._value = value
        self._root = root
        self._path = path if path is not None else ExpressionPath("E.entity(<root>)")
        self._error = error

    def eval(self):
        if self._error is not None:
            raise self._error.terminal("eval()")
        return self._value

    def _scalar(self, field, canonical, method, relation_id=False):
        path = self._path.member(canonical, method)
        if self._error is not None:
            return ValueExpression(error=self._error.with_path(path))
        if self._value is None:
            return ValueExpression(None)
        if field not in getattr(self._value, "_loaded_fields", set()):
            return ValueExpression(error=TeaQLNotLoadedError(path.mark_missing(), canonical))
        value = getattr(self._value, field)
        if relation_id and value is not None and not isinstance(value, (int, str)):
            value = getattr(value, "id", None)
        return ValueExpression(value)

    def _relation(self, field, canonical, method, expression_type):
        path = self._path.member(canonical, method)
        if self._error is not None:
            return expression_type(None, self._root, path, self._error.with_path(path))
        if self._value is None:
            return expression_type(None, self._root, path)
        if field not in getattr(self._value, "_loaded_fields", set()):
            return expression_type(None, self._root, path, TeaQLNotLoadedError(path.mark_missing(), canonical))
        value = getattr(self._value, field)
        if value is not None and isinstance(value, (int, str)):
            return expression_type(None, self._root, path, TeaQLNotLoadedError(path.mark_missing(), canonical))
        return expression_type(value, self._root, path)

    def _list(self, field, canonical, method, item_expression):
        path = self._path.member(canonical, method)
        if self._error is not None:
            return ListExpression([], self._root, path, item_expression, self._error.with_path(path))
        if self._value is None:
            return ListExpression([], self._root, path, item_expression)
        if field not in getattr(self._value, "_loaded_fields", set()):
            return ListExpression([], self._root, path, item_expression, TeaQLNotLoadedError(path.mark_missing(), canonical))
        return ListExpression(getattr(self._value, "_" + field), self._root, path, item_expression)


class ListExpression:
    def __init__(self, values, root, path, item_expression, error=None):
        self._values = values
        self._root = root
        self._path = path
        self._item_expression = item_expression
        self._error = error

    def size(self):
        return (ValueExpression(error=self._error.with_path(self._path.operation("size()")))
                if self._error else ValueExpression(len(self._values)))

    def first(self):
        return self._item(0, first=True)

    def get(self, index):
        return self._item(index)

    def _item(self, index, first=False):
        path = self._path.index(index, first)
        if self._error is not None:
            return self._item_expression(None, self._root, path, self._error.with_path(path))
        value = self._values[index] if 0 <= index < len(self._values) else None
        return self._item_expression(value, self._root, path)


class RetailGroupExpression(EntityExpression):
    def id(self):
        return self._scalar("id", "id", "id")
    def name(self):
        return self._scalar("name", "name", "name")
    def create_time(self):
        return self._scalar("createTime", "create_time", "create_time")
    def update_time(self):
        return self._scalar("updateTime", "update_time", "update_time")
    def version(self):
        return self._scalar("version", "version", "version")
    def sales_region_list(self):
        return self._list("sales_region_list", "sales_region_list", "sales_region_list", SalesRegionExpression)
    def member_account_list(self):
        return self._list("member_account_list", "member_account_list", "member_account_list", MemberAccountExpression)
    def product_category_list(self):
        return self._list("product_category_list", "product_category_list", "product_category_list", ProductCategoryExpression)
    def sales_channel_list(self):
        return self._list("sales_channel_list", "sales_channel_list", "sales_channel_list", SalesChannelExpression)
    def order_status_list(self):
        return self._list("order_status_list", "order_status_list", "order_status_list", OrderStatusExpression)
    def refund_status_list(self):
        return self._list("refund_status_list", "refund_status_list", "refund_status_list", RefundStatusExpression)
    pass

class SalesRegionExpression(EntityExpression):
    def id(self):
        return self._scalar("id", "id", "id")
    def region_code(self):
        return self._scalar("regionCode", "region_code", "region_code")
    def name(self):
        return self._scalar("name", "name", "name")
    def create_time(self):
        return self._scalar("createTime", "create_time", "create_time")
    def update_time(self):
        return self._scalar("updateTime", "update_time", "update_time")
    def version(self):
        return self._scalar("version", "version", "version")
    def retail_group_id(self):
        return self._scalar("retailGroup", "retail_group", "retail_group_id", relation_id=True)

    def retail_group(self):
        return self._relation("retailGroup", "retail_group", "retail_group", RetailGroupExpression)
    def retail_store_list(self):
        return self._list("retail_store_list", "retail_store_list", "retail_store_list", RetailStoreExpression)
    pass

class RetailStoreExpression(EntityExpression):
    def id(self):
        return self._scalar("id", "id", "id")
    def store_code(self):
        return self._scalar("storeCode", "store_code", "store_code")
    def name(self):
        return self._scalar("name", "name", "name")
    def floor_sqm(self):
        return self._scalar("floorSqm", "floor_sqm", "floor_sqm")
    def create_time(self):
        return self._scalar("createTime", "create_time", "create_time")
    def update_time(self):
        return self._scalar("updateTime", "update_time", "update_time")
    def version(self):
        return self._scalar("version", "version", "version")
    def sales_region_id(self):
        return self._scalar("salesRegion", "sales_region", "sales_region_id", relation_id=True)

    def sales_region(self):
        return self._relation("salesRegion", "sales_region", "sales_region", SalesRegionExpression)
    def sales_order_list(self):
        return self._list("sales_order_list", "sales_order_list", "sales_order_list", SalesOrderExpression)
    pass

class MemberAccountExpression(EntityExpression):
    def id(self):
        return self._scalar("id", "id", "id")
    def member_code(self):
        return self._scalar("memberCode", "member_code", "member_code")
    def create_time(self):
        return self._scalar("createTime", "create_time", "create_time")
    def update_time(self):
        return self._scalar("updateTime", "update_time", "update_time")
    def version(self):
        return self._scalar("version", "version", "version")
    def retail_group_id(self):
        return self._scalar("retailGroup", "retail_group", "retail_group_id", relation_id=True)

    def retail_group(self):
        return self._relation("retailGroup", "retail_group", "retail_group", RetailGroupExpression)
    def sales_order_list(self):
        return self._list("sales_order_list", "sales_order_list", "sales_order_list", SalesOrderExpression)
    pass

class ProductCategoryExpression(EntityExpression):
    def id(self):
        return self._scalar("id", "id", "id")
    def name(self):
        return self._scalar("name", "name", "name")
    def category_code(self):
        return self._scalar("categoryCode", "category_code", "category_code")
    def create_time(self):
        return self._scalar("createTime", "create_time", "create_time")
    def update_time(self):
        return self._scalar("updateTime", "update_time", "update_time")
    def version(self):
        return self._scalar("version", "version", "version")
    def retail_group_id(self):
        return self._scalar("retailGroup", "retail_group", "retail_group_id", relation_id=True)

    def retail_group(self):
        return self._relation("retailGroup", "retail_group", "retail_group", RetailGroupExpression)
    def stock_item_list(self):
        return self._list("stock_item_list", "stock_item_list", "stock_item_list", StockItemExpression)
    pass

class StockItemExpression(EntityExpression):
    def id(self):
        return self._scalar("id", "id", "id")
    def sku_code(self):
        return self._scalar("skuCode", "sku_code", "sku_code")
    def name(self):
        return self._scalar("name", "name", "name")
    def create_time(self):
        return self._scalar("createTime", "create_time", "create_time")
    def update_time(self):
        return self._scalar("updateTime", "update_time", "update_time")
    def version(self):
        return self._scalar("version", "version", "version")
    def product_category_id(self):
        return self._scalar("productCategory", "product_category", "product_category_id", relation_id=True)

    def product_category(self):
        return self._relation("productCategory", "product_category", "product_category", ProductCategoryExpression)
    def sales_line_list(self):
        return self._list("sales_line_list", "sales_line_list", "sales_line_list", SalesLineExpression)
    pass

class SalesChannelExpression(EntityExpression):
    def id(self):
        return self._scalar("id", "id", "id")
    def name(self):
        return self._scalar("name", "name", "name")
    def code(self):
        return self._scalar("code", "code", "code")
    def color(self):
        return self._scalar("color", "color", "color")
    def display_order(self):
        return self._scalar("displayOrder", "display_order", "display_order")
    def progress(self):
        return self._scalar("progress", "progress", "progress")
    def version(self):
        return self._scalar("version", "version", "version")
    def retail_group_id(self):
        return self._scalar("retailGroup", "retail_group", "retail_group_id", relation_id=True)

    def retail_group(self):
        return self._relation("retailGroup", "retail_group", "retail_group", RetailGroupExpression)
    def sales_order_list(self):
        return self._list("sales_order_list", "sales_order_list", "sales_order_list", SalesOrderExpression)
    pass

class OrderStatusExpression(EntityExpression):
    def id(self):
        return self._scalar("id", "id", "id")
    def name(self):
        return self._scalar("name", "name", "name")
    def code(self):
        return self._scalar("code", "code", "code")
    def color(self):
        return self._scalar("color", "color", "color")
    def display_order(self):
        return self._scalar("displayOrder", "display_order", "display_order")
    def progress(self):
        return self._scalar("progress", "progress", "progress")
    def version(self):
        return self._scalar("version", "version", "version")
    def retail_group_id(self):
        return self._scalar("retailGroup", "retail_group", "retail_group_id", relation_id=True)

    def retail_group(self):
        return self._relation("retailGroup", "retail_group", "retail_group", RetailGroupExpression)
    def sales_order_list(self):
        return self._list("sales_order_list", "sales_order_list", "sales_order_list", SalesOrderExpression)
    pass

class SalesOrderExpression(EntityExpression):
    def id(self):
        return self._scalar("id", "id", "id")
    def order_number(self):
        return self._scalar("orderNumber", "order_number", "order_number")
    def business_date(self):
        return self._scalar("businessDate", "business_date", "business_date")
    def currency_code(self):
        return self._scalar("currencyCode", "currency_code", "currency_code")
    def total_minor(self):
        return self._scalar("totalMinor", "total_minor", "total_minor")
    def cost_minor(self):
        return self._scalar("costMinor", "cost_minor", "cost_minor")
    def create_time(self):
        return self._scalar("createTime", "create_time", "create_time")
    def update_time(self):
        return self._scalar("updateTime", "update_time", "update_time")
    def version(self):
        return self._scalar("version", "version", "version")
    def retail_store_id(self):
        return self._scalar("retailStore", "retail_store", "retail_store_id", relation_id=True)

    def retail_store(self):
        return self._relation("retailStore", "retail_store", "retail_store", RetailStoreExpression)
    def member_account_id(self):
        return self._scalar("memberAccount", "member_account", "member_account_id", relation_id=True)

    def member_account(self):
        return self._relation("memberAccount", "member_account", "member_account", MemberAccountExpression)
    def sales_channel_id(self):
        return self._scalar("salesChannel", "sales_channel", "sales_channel_id", relation_id=True)

    def sales_channel(self):
        return self._relation("salesChannel", "sales_channel", "sales_channel", SalesChannelExpression)
    def order_status_id(self):
        return self._scalar("orderStatus", "order_status", "order_status_id", relation_id=True)

    def order_status(self):
        return self._relation("orderStatus", "order_status", "order_status", OrderStatusExpression)
    def sales_line_list(self):
        return self._list("sales_line_list", "sales_line_list", "sales_line_list", SalesLineExpression)
    pass

class SalesLineExpression(EntityExpression):
    def id(self):
        return self._scalar("id", "id", "id")
    def quantity(self):
        return self._scalar("quantity", "quantity", "quantity")
    def unit_price_minor(self):
        return self._scalar("unitPriceMinor", "unit_price_minor", "unit_price_minor")
    def discount_minor(self):
        return self._scalar("discountMinor", "discount_minor", "discount_minor")
    def line_amount_minor(self):
        return self._scalar("lineAmountMinor", "line_amount_minor", "line_amount_minor")
    def unit_cost_minor(self):
        return self._scalar("unitCostMinor", "unit_cost_minor", "unit_cost_minor")
    def create_time(self):
        return self._scalar("createTime", "create_time", "create_time")
    def update_time(self):
        return self._scalar("updateTime", "update_time", "update_time")
    def version(self):
        return self._scalar("version", "version", "version")
    def sales_order_id(self):
        return self._scalar("salesOrder", "sales_order", "sales_order_id", relation_id=True)

    def sales_order(self):
        return self._relation("salesOrder", "sales_order", "sales_order", SalesOrderExpression)
    def stock_item_id(self):
        return self._scalar("stockItem", "stock_item", "stock_item_id", relation_id=True)

    def stock_item(self):
        return self._relation("stockItem", "stock_item", "stock_item", StockItemExpression)
    def return_credit_list(self):
        return self._list("return_credit_list", "return_credit_list", "return_credit_list", ReturnCreditExpression)
    pass

class RefundStatusExpression(EntityExpression):
    def id(self):
        return self._scalar("id", "id", "id")
    def name(self):
        return self._scalar("name", "name", "name")
    def code(self):
        return self._scalar("code", "code", "code")
    def color(self):
        return self._scalar("color", "color", "color")
    def display_order(self):
        return self._scalar("displayOrder", "display_order", "display_order")
    def progress(self):
        return self._scalar("progress", "progress", "progress")
    def version(self):
        return self._scalar("version", "version", "version")
    def retail_group_id(self):
        return self._scalar("retailGroup", "retail_group", "retail_group_id", relation_id=True)

    def retail_group(self):
        return self._relation("retailGroup", "retail_group", "retail_group", RetailGroupExpression)
    def return_credit_list(self):
        return self._list("return_credit_list", "return_credit_list", "return_credit_list", ReturnCreditExpression)
    pass

class ReturnCreditExpression(EntityExpression):
    def id(self):
        return self._scalar("id", "id", "id")
    def credit_number(self):
        return self._scalar("creditNumber", "credit_number", "credit_number")
    def credit_date(self):
        return self._scalar("creditDate", "credit_date", "credit_date")
    def returned_units(self):
        return self._scalar("returnedUnits", "returned_units", "returned_units")
    def refund_minor(self):
        return self._scalar("refundMinor", "refund_minor", "refund_minor")
    def recovered_cost_minor(self):
        return self._scalar("recoveredCostMinor", "recovered_cost_minor", "recovered_cost_minor")
    def create_time(self):
        return self._scalar("createTime", "create_time", "create_time")
    def update_time(self):
        return self._scalar("updateTime", "update_time", "update_time")
    def version(self):
        return self._scalar("version", "version", "version")
    def sales_line_id(self):
        return self._scalar("salesLine", "sales_line", "sales_line_id", relation_id=True)

    def sales_line(self):
        return self._relation("salesLine", "sales_line", "sales_line", SalesLineExpression)
    def refund_status_id(self):
        return self._scalar("refundStatus", "refund_status", "refund_status_id", relation_id=True)

    def refund_status(self):
        return self._relation("refundStatus", "refund_status", "refund_status", RefundStatusExpression)
    pass

class E:
    @staticmethod
    def retail_group(value):
        return RetailGroupExpression(value, path=ExpressionPath(
            "E.retail_group(<root>)", JsonFieldNamingProfile.parse("camelCase")))
    @staticmethod
    def sales_region(value):
        return SalesRegionExpression(value, path=ExpressionPath(
            "E.sales_region(<root>)", JsonFieldNamingProfile.parse("camelCase")))
    @staticmethod
    def retail_store(value):
        return RetailStoreExpression(value, path=ExpressionPath(
            "E.retail_store(<root>)", JsonFieldNamingProfile.parse("camelCase")))
    @staticmethod
    def member_account(value):
        return MemberAccountExpression(value, path=ExpressionPath(
            "E.member_account(<root>)", JsonFieldNamingProfile.parse("camelCase")))
    @staticmethod
    def product_category(value):
        return ProductCategoryExpression(value, path=ExpressionPath(
            "E.product_category(<root>)", JsonFieldNamingProfile.parse("camelCase")))
    @staticmethod
    def stock_item(value):
        return StockItemExpression(value, path=ExpressionPath(
            "E.stock_item(<root>)", JsonFieldNamingProfile.parse("camelCase")))
    @staticmethod
    def sales_channel(value):
        return SalesChannelExpression(value, path=ExpressionPath(
            "E.sales_channel(<root>)", JsonFieldNamingProfile.parse("camelCase")))
    @staticmethod
    def order_status(value):
        return OrderStatusExpression(value, path=ExpressionPath(
            "E.order_status(<root>)", JsonFieldNamingProfile.parse("camelCase")))
    @staticmethod
    def sales_order(value):
        return SalesOrderExpression(value, path=ExpressionPath(
            "E.sales_order(<root>)", JsonFieldNamingProfile.parse("camelCase")))
    @staticmethod
    def sales_line(value):
        return SalesLineExpression(value, path=ExpressionPath(
            "E.sales_line(<root>)", JsonFieldNamingProfile.parse("camelCase")))
    @staticmethod
    def refund_status(value):
        return RefundStatusExpression(value, path=ExpressionPath(
            "E.refund_status(<root>)", JsonFieldNamingProfile.parse("camelCase")))
    @staticmethod
    def return_credit(value):
        return ReturnCreditExpression(value, path=ExpressionPath(
            "E.return_credit(<root>)", JsonFieldNamingProfile.parse("camelCase")))
    pass