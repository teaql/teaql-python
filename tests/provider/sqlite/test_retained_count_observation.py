"""Real SQLite capacity fallback must survive its independent count helper."""
import asyncio
import aiosqlite
import pytest

from teaql.core.meta import EntityDescriptor,PropertyDescriptor
from teaql.core.query import SelectQuery
from teaql.core.request_tree import QueryOperation
from teaql.core.value import DataType
from teaql.data_service import QueryRequest
from teaql.provider.sqlite import SimpleSchemaProvider
from teaql.provider.sqlite.dialect import SqliteDialect
from teaql.provider.sqlite.transport import SqliteTransport
from teaql.runtime import RuntimeModule
from teaql.runtime.context import InMemoryIdSetStore
from teaql.runtime.query_list import execute_typed_list
from teaql.sql.executor import SqlDataServiceExecutor


@pytest.mark.asyncio
@pytest.mark.parametrize('fault',['none','helper-error','invalid-count'])
async def test_capacity_observation_survives_exact_count_and_helper_failures(tmp_path,fault):
    descriptor=EntityDescriptor('Order').table_name('orders')
    descriptor.property(PropertyDescriptor('id',DataType.I64).is_id())
    descriptor.property(PropertyDescriptor('version',DataType.I64).is_version())
    schema=SimpleSchemaProvider();schema.register_entity(descriptor)
    context=RuntimeModule.new().entity(descriptor).into_context()
    path=tmp_path/'retained-count.sqlite'
    async with aiosqlite.connect(path) as connection:
        await connection.execute('CREATE TABLE orders (id INTEGER PRIMARY KEY, version INTEGER)')
        await connection.executemany('INSERT INTO orders VALUES (?,1)',[(1,),(2,),(3,)])
        await connection.commit()
    service=SqlDataServiceExecutor(SqliteDialect(),SqliteTransport(str(path)),schema)
    context.insert_resource('dataService',service);context.set_id_set_store(InMemoryIdSetStore())
    context.enable_select_sql_log();original_query=service.query;original_error=RuntimeError('injected count-helper error')

    async def query_with_helper_fault(ctx,request):
        result=await original_query(ctx,request)
        # Both rows and COUNT still run on the real provider. Only the helper's
        # post-provider error/result is injected in the two error-path controls.
        if request.query.aggregates:
            if fault=='helper-error':raise original_error
            if fault=='invalid-count':result.rows[0]['n']=True
        return result

    service.query=query_with_helper_fault
    query=(SelectQuery('Order').project('id','version').order_asc('id').offset(1).limit(1)
        .optimize_pagination_with_id_set_config('count-observation',300,1).count_field('id','n')
        .comment('Read one retained-page capacity fallback').purpose('Preserve row-plan evidence across exact count'))
    try:
        action=execute_typed_list(context,QueryRequest(query),lambda row:row['id'],
            count_operation=QueryOperation('named-count','count_as','n'),count_alias='n')
        if fault=='none':
            rows=await action
            assert list(rows)==[2] and rows.total_count==3 and rows.aggregations=={'n':3}
        elif fault=='helper-error':
            with pytest.raises(RuntimeError) as caught:await action
            assert caught.value is original_error
        else:
            with pytest.raises(RuntimeError,match='exact list count'):await action
        assert any('COUNT(' in entry.sql for entry in context.sql_logs()),'Actual independent COUNT must execute'
        assert context.id_set_plan()=='ID_SET_FALLBACK_LIMIT_EXCEEDED'
        assert context.id_set_count()==(2,'LOWER_BOUND')
        async with aiosqlite.connect(path) as connection:
            assert await (await connection.execute('SELECT * FROM orders ORDER BY id')).fetchall()==[(1,1),(2,1),(3,1)]
    finally:
        try:await service.close()
        finally:await asyncio.to_thread(context.runtime_telemetry().shutdown)
