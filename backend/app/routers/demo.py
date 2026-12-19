from __future__ import annotations

import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from typing import Any

import pyodbc
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from backend.app.core.security import require_roles
from backend.app.db.session import get_raw_pyodbc_conn, query_all, row_to_dict

router = APIRouter(prefix="/api/demo", tags=["DB Lab Defense Showcase"])

FORBIDDEN_SQLI_TOKENS = re.compile(r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|EXEC|EXECUTE|TRUNCATE|CREATE|MERGE|GRANT|REVOKE|DENY)\b|;", re.IGNORECASE)


class ConcurrencyDemoRequest(BaseModel):
    branch_id: int = 1
    court_id: int = 1
    play_date: date
    slot_id: int = Field(..., ge=1, le=36)


@router.post("/concurrency-test")
def run_concurrency_demo(body: ConcurrencyDemoRequest, user: dict[str, Any] = Depends(require_roles("Admin", "Manager"))):
    """
    Fires 2 simultaneous SQL Server connections using a Thread Barrier to book the exact same
    (CourtID, PlayDate, SlotID). Proves UPDLOCK/HOLDLOCK + sp_getapplock + UX_BookingSlots_NoDoubleBook!
    """
    slots_json = json.dumps([{"court_id": body.court_id, "play_date": body.play_date.isoformat(), "slot_id": body.slot_id}])
    barrier = threading.Barrier(2)

    def worker(label: str, phone: str) -> dict[str, Any]:
        t0 = time.perf_counter()
        conn = get_raw_pyodbc_conn(autocommit=True)
        try:
            cur = conn.cursor()
            barrier.wait(timeout=5)
            cur.execute(
                "EXEC booking.usp_CreateBooking @BranchID=?, @GuestName=?, @GuestPhone=?, @SlotsJson=?",
                (body.branch_id, label, phone, slots_json),
            )
            cols = [c[0] for c in cur.description]
            row = cur.fetchone()
            ms = round((time.perf_counter() - t0) * 1000, 2)
            return {"worker": label, "status": "SUCCESS", "http_equivalent": 201, "elapsed_ms": ms, "data": row_to_dict(cols, tuple(row))}
        except pyodbc.Error as exc:
            ms = round((time.perf_counter() - t0) * 1000, 2)
            return {"worker": label, "status": "BLOCKED", "http_equivalent": 409, "elapsed_ms": ms, "sql_error": str(exc)[:260]}
        finally:
            conn.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(worker, "Concurrent User A", "0908111111")
        f2 = pool.submit(worker, "Concurrent User B", "0908222222")
        results = [f1.result(), f2.result()]

    return {
        "target": {"branch_id": body.branch_id, "court_id": body.court_id, "play_date": body.play_date.isoformat(), "slot_id": body.slot_id},
        "summary": {
            "winners": sum(1 for r in results if r["status"] == "SUCCESS"),
            "blocked": sum(1 for r in results if r["status"] == "BLOCKED"),
        },
        "results": results,
    }


@router.get("/sqli-compare")
def run_sqli_sandbox(
    keyword: str = Query(default="' OR 1=1 --"),
    user: dict[str, Any] = Depends(require_roles("Admin", "Manager")),
):
    """
    Safe Read-Only Educational SQL Injection Sandbox on public org.Courts.
    Blocks destructive keywords/semicolons and runs inside a rolled-back read transaction.
    """
    if FORBIDDEN_SQLI_TOKENS.search(keyword):
        raise HTTPException(
            status_code=400,
            detail={"error_code": "SANDBOX_BLOCKED", "message": "Sandbox chỉ cho phép minh họa SELECT (ví dụ: ' OR 1=1 --), chặn lệnh ghi/DDL/dấu chấm phẩy."},
        )

    vuln_sql = f"SELECT CourtID, CourtCode, CourtName, CourtType, Status FROM org.Courts WHERE CourtName = N'{keyword}'"
    safe_sql = "SELECT CourtID, CourtCode, CourtName, CourtType, Status FROM org.Courts WHERE CourtName = :keyword"

    # 1. Vulnerable concatenation (isolated read-only transaction rolled back)
    vuln_rows: list[dict[str, Any]] = []
    vuln_error: str | None = None
    conn = get_raw_pyodbc_conn(autocommit=False)
    try:
        cur = conn.cursor()
        cur.execute(vuln_sql)
        cols = [c[0] for c in cur.description]
        vuln_rows = [row_to_dict(cols, tuple(r)) for r in cur.fetchall()]
    except Exception as exc:
        vuln_error = str(exc)[:220]
    finally:
        conn.rollback()
        conn.close()

    # 2. Safe Parameterized Query (SQLAlchemy)
    safe_rows = query_all(safe_sql, {"keyword": keyword})

    return {
        "input_keyword": keyword,
        "vulnerable": {"sql": vuln_sql, "row_count": len(vuln_rows), "error": vuln_error, "rows": vuln_rows[:10]},
        "parameterized": {"sql": safe_sql, "row_count": len(safe_rows), "rows": safe_rows[:10]},
    }


@router.get("/role-privacy-proof")
def run_role_privacy_proof(user: dict[str, Any] = Depends(require_roles("Admin", "Manager"))):
    """
    Executes live SQL Server impersonation (EXECUTE AS USER = 'user_sys_admin_demo')
    to prove GRANT on org/audit and DENY (Error 229) on customer PII!
    """
    probes = [
        ("SELECT COUNT(*) AS Cnt FROM org.Branches", "Allowed: Infrastructure (org.Branches)"),
        ("SELECT COUNT(*) AS Cnt FROM audit.AuditLogs", "Allowed: PII-Free Audit Logs (audit.AuditLogs)"),
        ("SELECT TOP 1 FullName, Phone FROM customer.Customers", "DENIED: Customer PII Schema (customer.Customers)"),
        ("SELECT TOP 1 GuestPhone FROM booking.Bookings", "DENIED: Column-Level PII (booking.Bookings.GuestPhone)"),
    ]
    conn = get_raw_pyodbc_conn(autocommit=True)
    results = []
    try:
        cur = conn.cursor()
        cur.execute("EXECUTE AS USER = 'user_sys_admin_demo';")
        try:
            for sql, label in probes:
                try:
                    row = cur.execute(sql).fetchone()
                    results.append({"label": label, "sql": sql, "allowed": True, "result": str(tuple(row)) if row else "0 rows"})
                except pyodbc.Error as exc:
                    results.append({"label": label, "sql": sql, "allowed": False, "sql_error": str(exc)[:260]})
        finally:
            cur.execute("REVERT;")
    finally:
        conn.close()

    return {"impersonated_user": "user_sys_admin_demo", "role": "role_sys_admin", "probes": results}
