"""Grouped reverse aggregates retain all result rows, independently per owner."""

from contextlib import closing
from copy import deepcopy
import sqlite3

import pytest

from teaql.core.expr import Expr, column
from teaql.core.meta import EntityDescriptor, PropertyDescriptor, RelationDescriptor
from teaql.core.query import SelectQuery
from teaql.core.value import DataType
from teaql.data_service import QueryRequest
from teaql.provider.sqlite import SimpleSchemaProvider, create_sqlite_service
from teaql.runtime import RuntimeModule


def stores():
    return (SelectQuery("Store").order_asc("id").limit(10)
            .comment("Read grouped sales").purpose("Check per-store statistics"))


def orders():
    return SelectQuery("Sale").limit(10)


@pytest.mark.asyncio
async def test_stats_from_independent_groups_and_scalar(tmp_path):
    store = EntityDescriptor("Store").table_name("store")
    sale = EntityDescriptor("Sale").table_name("sale")
    schema = SimpleSchemaProvider()
    for entity in (store, sale):
        entity.property(PropertyDescriptor("id", DataType.I64).is_id())
        entity.property(PropertyDescriptor("version", DataType.I64).is_version())
        schema.register_entity(entity)
    store.relation(RelationDescriptor("sales", "Sale").foreign("owner").many())
    sale.property(PropertyDescriptor("owner", DataType.I64).column_name("owner_id"))
    sale.property(PropertyDescriptor("category", DataType.I64).column_name("category_id"))
    sale.property(PropertyDescriptor("amount", DataType.I64))
    path = tmp_path / "stats.sqlite"
    service = create_sqlite_service(str(path), schema)
    context = RuntimeModule.new().entity(store).entity(sale).into_context().with_schema_provider(service)
    try:
        await context.ensure_schema()
        with closing(sqlite3.connect(path)) as db:
            db.executescript("""
                INSERT INTO store (id,version) VALUES (1,1),(2,1),(3,1);
                INSERT INTO sale (id,version,owner_id,category_id,amount)
                VALUES (1,1,1,1,7),(2,1,1,2,12),(3,1,1,1,13),(4,1,2,1,30),(5,1,2,3,21);
            """)
        grouped = (orders().group_by("category").project_expr("kind", column("category"))
                   .count("orders").sum("amount", "total"))
        query = stores().stats_from("sales", "all", grouped)
        query.stats_from("sales", "last", grouped.order_desc("category").limit(1))
        query.stats_from("sales", "selected", grouped.filter(Expr.eq("category", 1)))
        query.stats_from("sales", "total", orders().sum("amount", "sum"), True)
        query.stats_from("sales", "count", orders(), True)
        original = deepcopy(query)
        expected = [
            [{"kind": 1, "orders": 2, "total": 20}, {"kind": 2, "orders": 1, "total": 12}],
            [{"kind": 1, "orders": 1, "total": 30}, {"kind": 3, "orders": 1, "total": 21}],
            [],
        ]
        for _ in range(2):
            result = await service.query(context, QueryRequest(query))
            assert query == original
            assert len(result.rows) == 3
            for i, row in enumerate(result.rows):
                assert row["all"] == expected[i]
                assert row["last"] == expected[i][-1:]
                assert row["selected"] == expected[i][:1]
                assert row["total"] == [32, 51, None][i]
                assert row["count"] == [3, 2, 0][i]
        for alias, child in (("id", orders()), ("wrong", stores()), ("ownerKey", orders().count("owner_id"))):
            with pytest.raises(ValueError, match="stats_from"):
                await service.query(context, QueryRequest(stores().stats_from("sales", alias, child)))
    finally:
        await service.close()


def test_stats_from_rejects_ambiguous_shapes():
    with pytest.raises(ValueError, match="duplicate"):
        stores().stats_from("sales", "same", orders()).stats_from("sales", "same", orders())
    with pytest.raises(ValueError, match="duplicate"):
        stores().stats_from("sales", "mixed", orders().group_by("category").count("category"))
    for child in (orders().group_by("category"), orders().count("n").sum("amount", "a")):
        with pytest.raises(ValueError, match="scalar"):
            stores().stats_from("sales", "mixed", child, True)
