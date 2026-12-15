import json
import aiomysql
from decimal import Decimal
from datetime import date, datetime, timezone
from typing import List, Dict, Any, Optional, AsyncIterator
from teaql.sql.executor import SqlTransactionTransport, SqlTransactionTransportTx
from teaql.sql.types import CompiledQuery
from teaql.core.value import Value, DataType, Timestamp

class MysqlTransport(SqlTransactionTransport):
    def __init__(self, db_url: str):
        self.db_url = db_url

    def _parse_url(self):
        # basic simplistic parser for mysql://user:pass@host:port/db
        url = self.db_url.replace("mysql://", "")
        auth, host_path = url.split("@", 1)
        user, password = auth.split(":", 1)
        host_port, db = host_path.split("/", 1)
        def parse_address():
            if ":" in host_port:
                host, port = host_port.split(":", 1)
                port = int(port)
                return host, port
            host = host_port
            port = 3306
            return host, port

        host, port = parse_address()
        return user, password, host, port, db

    def _bind_values(self, params: List[Value]) -> tuple:
        res = []
        for v in params:
            if v._data is None:
                res.append(None)
                continue
            if getattr(v, '_type_hint', None) == DataType.Json or isinstance(v._data, (dict, list)):
                res.append(json.dumps(v._data))
                continue
            if getattr(v, '_type_hint', None) == DataType.Timestamp or isinstance(v._data, Timestamp):
                if hasattr(v._data, "millis"):
                    res.append(datetime.fromtimestamp(v._data.millis / 1000.0, tz=timezone.utc).replace(tzinfo=None))
                    continue
                res.append(v._data)
                continue
            res.append(v._data)
        return tuple(res)
        
    def _decode_value(self, val: Any) -> Any:
        if val is None:
            return None
        if isinstance(val, str) and val.startswith("{") and val.endswith("}"):
            try:
                return json.loads(val)
            except json.JSONDecodeError:
                pass
        if isinstance(val, datetime):
            return Timestamp(int(val.replace(tzinfo=timezone.utc).timestamp() * 1000))
        return val

    async def fetch_all_sql(self, query: CompiledQuery) -> List[Dict[str, Any]]:
        sql = query.sql_with_comment()
        params = self._bind_values(query.params)
        user, password, host, port, db = self._parse_url()
        
        conn = await aiomysql.connect(host=host, port=port, user=user, password=password, db=db, cursorclass=aiomysql.DictCursor)
        try:
            async with conn.cursor() as cur:
                await cur.execute(sql, params)
                rows = await cur.fetchall()
                results = []
                for row in rows:
                    record = {}
                    for key, val in row.items():
                        record[key] = self._decode_value(val)
                    results.append(record)
                return results
        finally:
            conn.close()

    async def stream_sql(self, query: CompiledQuery, chunk_size: int) -> AsyncIterator[List[Dict[str, Any]]]:
        user, password, host, port, db = self._parse_url()
        conn = await aiomysql.connect(host=host, port=port, user=user, password=password, db=db, cursorclass=aiomysql.SSDictCursor)
        try:
            async with conn.cursor() as cur:
                await cur.execute(query.sql_with_comment(), self._bind_values(query.params))
                while True:
                    rows = await cur.fetchmany(chunk_size)
                    if not rows: break
                    yield [{key: self._decode_value(val) for key, val in row.items()} for row in rows]
        finally:
            conn.close()

    async def execute_sql(self, query: CompiledQuery) -> tuple[int, int]:
        sql = query.sql_with_comment()
        params = self._bind_values(query.params)
        user, password, host, port, db = self._parse_url()
        
        conn = await aiomysql.connect(host=host, port=port, user=user, password=password, db=db)
        try:
            async with conn.cursor() as cur:
                await cur.execute(sql, params)
                await conn.commit()
                return cur.rowcount, cur.lastrowid
        finally:
            conn.close()

    async def begin_sql(self) -> SqlTransactionTransportTx:
        user, password, host, port, db = self._parse_url()
        conn = await aiomysql.connect(
            host=host, port=port, user=user, password=password, db=db,
            cursorclass=aiomysql.DictCursor, autocommit=False,
        )
        try:
            await conn.begin()
            return _MysqlTransaction(conn, self)
        except BaseException:
            conn.close()
            raise


class _MysqlTransaction(SqlTransactionTransportTx):
    def __init__(self, conn, owner: MysqlTransport):
        self._conn = conn
        self._owner = owner

    async def fetch_all_sql(self, query: CompiledQuery) -> List[Dict[str, Any]]:
        async with self._conn.cursor() as cursor:
            await cursor.execute(query.sql_with_comment(), self._owner._bind_values(query.params))
            rows = await cursor.fetchall()
            return [
                {key: self._owner._decode_value(value) for key, value in row.items()}
                for row in rows
            ]

    async def execute_sql(self, query: CompiledQuery) -> tuple[int, int]:
        async with self._conn.cursor() as cursor:
            await cursor.execute(query.sql_with_comment(), self._owner._bind_values(query.params))
            return cursor.rowcount, cursor.lastrowid

    async def commit_sql(self) -> None:
        try:
            await self._conn.commit()
        except BaseException:
            try:
                self._conn.close()
            except BaseException:
                pass
            raise
        try:
            self._conn.close()
        except BaseException as failure:
            from teaql.runtime.graph_session import GraphCommittedError
            raise GraphCommittedError((failure,)) from None

    async def rollback_sql(self) -> None:
        try:
            await self._conn.rollback()
        finally:
            self._conn.close()
