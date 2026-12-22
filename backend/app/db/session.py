from __future__ import annotations

from datetime import date, datetime, time
from decimal import Decimal
from typing import Any
from urllib.parse import quote_plus

import pyodbc
from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine

from backend.app.core.config import settings


def build_engine() -> Engine:
    odbc_str = quote_plus(settings.odbc_connection_string())
    eng = create_engine(
        f"mssql+pyodbc:///?odbc_connect={odbc_str}",
        pool_pre_ping=True,
        pool_size=20,
        max_overflow=40,
        pool_timeout=30,
        future=True,
    )

    @event.listens_for(eng, "checkout")
    def _reset_stale_implicit_tran(dbapi_connection, _connection_record, _connection_proxy) -> None:
        # Ensure pooled pyodbc connections (including after pool_pre_ping SELECT 1)
        # never carry an older implicit transaction start time into Temporal DML.
        if not getattr(dbapi_connection, "autocommit", False):
            dbapi_connection.rollback()

    return eng


engine: Engine = build_engine()


def _serialize_val(val: Any) -> Any:
    if isinstance(val, Decimal):
        return float(val) if val % 1 != 0 else int(val)
    if isinstance(val, datetime):
        return val.isoformat(sep=" ", timespec="seconds")
    if isinstance(val, date):
        return val.isoformat()
    if isinstance(val, time):
        return val.strftime("%H:%M")
    return val


def row_to_dict(columns: list[str], row: tuple) -> dict[str, Any]:
    return {col: _serialize_val(val) for col, val in zip(columns, row)}


def get_raw_pyodbc_conn(autocommit: bool = True, timeout: int = 15) -> pyodbc.Connection:
    return pyodbc.connect(settings.odbc_connection_string(), autocommit=autocommit, timeout=timeout)


def query_all(sql: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    with engine.connect() as conn:
        result = conn.execute(text(sql), params or {})
        keys = list(result.keys())
        return [row_to_dict(keys, tuple(r)) for r in result.fetchall()]


def query_one(sql: str, params: dict[str, Any] | None = None) -> dict[str, Any] | None:
    rows = query_all(sql, params)
    return rows[0] if rows else None


def execute_write(sql: str, params: dict[str, Any] | None = None) -> int:
    with engine.begin() as conn:
        result = conn.execute(text(sql), params or {})
        return result.rowcount


def exec_sp_resultsets(sql: str, params: tuple[Any, ...] = ()) -> list[list[dict[str, Any]]]:
    """Execute a SQL Server Stored Procedure and collect all returned result sets cleanly via pyodbc."""
    conn = get_raw_pyodbc_conn(autocommit=True)
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        result_sets: list[list[dict[str, Any]]] = []
        while True:
            if cur.description is not None:
                cols = [col[0] for col in cur.description]
                rows = [row_to_dict(cols, tuple(r)) for r in cur.fetchall()]
                result_sets.append(rows)
            if not cur.nextset():
                break
        cur.close()
        return result_sets
    finally:
        conn.close()
