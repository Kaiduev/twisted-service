from __future__ import annotations
import json
import os
from typing import Any, Dict, Optional, Tuple

from txpostgres.txpostgres import ConnectionPool
from twisted.internet.defer import inlineCallbacks, Deferred

_POOL: Optional[ConnectionPool] = None
_POOL_STARTED: Optional[Deferred] = None


def _dsn_from_url(url: str) -> str:
    assert url.startswith("postgresql://"), "Only postgresql:// URLs are supported"
    url_ = url[len("postgresql://"):]
    creds, rest = url_.split("@", 1)
    user, password = creds.split(":", 1)
    hostport, dbname = rest.rsplit("/", 1)
    if ":" in hostport:
        host, port = hostport.split(":", 1)
    else:
        host, port = hostport, "5432"
    return f"dbname={dbname} user={user} password={password} host={host} port={port}"


def get_pool() -> ConnectionPool:
    global _POOL, _POOL_STARTED
    if _POOL is None:
        dsn = _dsn_from_url(os.environ.get("DATABASE_URL", "postgresql://cfg:cfg@localhost:5432/cfg"))
        _POOL = ConnectionPool("psycopg2", dsn=dsn)
        _POOL_STARTED = _POOL.start()
    return _POOL


@inlineCallbacks
def _wait_pool_ready() -> None:
    get_pool()
    if _POOL_STARTED is not None:
        yield _POOL_STARTED
    return None


@inlineCallbacks
def ensure_schema() -> None:
    yield _wait_pool_ready()
    pool = get_pool()
    sql = (
        "CREATE TABLE IF NOT EXISTS configurations ("
        "id SERIAL PRIMARY KEY,"
        "service TEXT NOT NULL,"
        "version INTEGER NOT NULL,"
        "payload JSONB NOT NULL,"
        "created_at TIMESTAMP NOT NULL DEFAULT NOW(),"
        "UNIQUE(service, version)"
        ");"
        "CREATE INDEX IF NOT EXISTS idx_configurations_service_created_at"
        " ON configurations(service, created_at DESC);"
    )
    yield pool.runOperation(sql)
    return None


@inlineCallbacks
def insert_config(service: str, version: Optional[int], payload: Dict[str, Any]) -> int:
    yield _wait_pool_ready()
    pool = get_pool()

    @inlineCallbacks
    def _tx(cur):
        yield cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (service,))
        if version is None:
            yield cur.execute(
                "SELECT COALESCE(MAX(version), 0) + 1 FROM configurations WHERE service = %s",
                (service,),
            )
            row = (yield cur.fetchone())
            next_ver = int(row[0])
        else:
            next_ver = int(version)
        yield cur.execute(
            "INSERT INTO configurations(service, version, payload) VALUES (%s, %s, %s::jsonb) RETURNING version",
            (service, next_ver, json.dumps(payload, ensure_ascii=False)),
        )
        row = (yield cur.fetchone())
        return int(row[0])

    ver = yield pool.runInteraction(_tx)
    return ver


@inlineCallbacks
def get_config(service: str, version: Optional[int]) -> Optional[Tuple[int, Dict[str, Any]]]:
    yield _wait_pool_ready()
    pool = get_pool()
    if version is None:
        sql = "SELECT version, payload FROM configurations WHERE service = %s ORDER BY version DESC LIMIT 1"
        params = (service,)
    else:
        sql = "SELECT version, payload FROM configurations WHERE service = %s AND version = %s"
        params = (service, version)
    rows = yield pool.runQuery(sql, params)
    if not rows:
        return None
    ver, payload = rows[0]
    return int(ver), payload


@inlineCallbacks
def get_history(service: str, limit: int = 50):
    yield _wait_pool_ready()
    pool = get_pool()
    rows = yield pool.runQuery(
        '''SELECT version,
                  to_char(created_at at time zone 'UTC',
                          'YYYY-MM-DD"T"HH24:MI:SS') as created_at
           FROM configurations
           WHERE service = %s
           ORDER BY version DESC
           LIMIT %s''',
        (service, limit),
    )
    return [{"version": int(v), "created_at": ts} for (v, ts) in rows]
