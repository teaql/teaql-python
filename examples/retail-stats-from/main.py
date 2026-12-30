"""Case 008. One typed request for four independent order distributions per store."""

import asyncio
import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from Q import Q
from requests.sales_order_request import SalesOrderRequest
from runtime_module import GENERATED_RUNTIME_MODULE
from teaql.provider.sqlite import create_sqlite_service
from teaql.runtime import UserContext


def orders() -> SalesOrderRequest:
    return (
        Q.sales_orders_minimal()
        .with_business_date_greater_than_or_equal_to(date(2026, 10, 1))
        .with_business_date_less_than(date(2026, 11, 1))
        .with_currency_code_is("CNY")
        .count_as("orders")
        .sum_total_minor_as("amount")
        .limit(100)
    )


def paid_orders() -> SalesOrderRequest:
    return orders().with_order_status_is_paid()


async def report(context: UserContext) -> None:
    stores = await (
        Q.retail_stores_minimal()
        .select_store_code()
        .stats_from_sales_orders_as("byStatus", orders().group_by_order_status_as("status"))
        .stats_from_sales_orders_as("byChannel", paid_orders().group_by_sales_channel_as("channel"))
        .stats_from_sales_orders_as("byMember", paid_orders().group_by_member_account_as("member"))
        .stats_from_sales_orders_as("byDay", paid_orders().group_by_business_date_as("day"))
        .order_by_store_code_ascending()
        .limit(10)
        .comment("Load October CNY order groups for each store, including empty stores")
        .purpose("Compare the order pipeline with paid sales by channel, member and day")
        .execute_for_list(context)
    )
    for store in stores:
        print(store.to_json())


async def main() -> None:
    with TemporaryDirectory(prefix="retail-stats-from-") as directory:
        path = Path(directory) / "retail.sqlite"
        context = UserContext.new().install(GENERATED_RUNTIME_MODULE)
        service = create_sqlite_service(str(path))
        try:
            context.insert_resource("dataService", service)
            await context.ensure_schema()
            with closing(sqlite3.connect(path)) as db:
                db.executescript(Path(__file__).with_name("seed.sql").read_text())
            await report(context)
        finally:
            await service.close()


if __name__ == "__main__":
    asyncio.run(main())
