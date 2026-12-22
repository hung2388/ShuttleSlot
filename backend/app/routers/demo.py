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
    bot_count: int = Field(default=5, ge=2, le=50)


def _extract_demo_sql_code(raw_err: str) -> str:
    if "50001" in raw_err or "SLOT_ALREADY_BOOKED" in raw_err:
        return "SLOT_ALREADY_BOOKED (50001)"
    if "2601" in raw_err or "2627" in raw_err or "UX_BookingSlots_NoDoubleBook" in raw_err:
        return "SLOT_ALREADY_BOOKED (2601)"
    if "50004" in raw_err or "OUTSIDE_OPERATING_HOURS" in raw_err or "INVALID_OR_INACTIVE_COURT" in raw_err:
        return "OUTSIDE_OPERATING_HOURS (50004)"
    if "50005" in raw_err or "SLOT_IN_PAST" in raw_err:
        return "SLOT_IN_PAST (50005)"
    if "50009" in raw_err or "COURT_UNDER_MAINTENANCE" in raw_err:
        return "COURT_UNDER_MAINTENANCE (50009)"
    if "1205" in raw_err:
        return "DEADLOCK_VICTIM (1205)"
    return "SQL_REJECTED"


@router.post("/concurrency-test")
def run_concurrency_demo(body: ConcurrencyDemoRequest, user: dict[str, Any] = Depends(require_roles("Admin", "Manager"))):
    """
    Fires N (2..50) independent SQL Server connections synced by threading.Barrier(N)
    to book the exact same (CourtID, PlayDate, SlotID).
    Reports each bot's REAL SQL Server @@SPID and millisecond timestamps!
    """
    n = body.bot_count
    slots_json = json.dumps([{"court_id": body.court_id, "play_date": body.play_date.isoformat(), "slot_id": body.slot_id}])

    # Pre-clean expired holds once before N bots hit the barrier to avoid 50-way cleanup lock contention
    prep_conn = get_raw_pyodbc_conn(autocommit=True)
    try:
        prep_cur = prep_conn.cursor()
        prep_cur.execute("EXEC booking.usp_ExpireUnpaidBookings @ReturnResult = 0")
        prep_cur.close()
    finally:
        prep_conn.close()

    barrier = threading.Barrier(n)
    # Pace Windows SSPI handshake burst on .\SQLEXPRESS while keeping all N connections open simultaneously
    conn_sem = threading.Semaphore(16)

    def worker(idx: int) -> dict[str, Any]:
        label = f"Bot #{idx:02d}"
        phone = f"0908{idx:06d}"
        conn: pyodbc.Connection | None = None
        spid = None
        hit_ts = None
        reached_barrier = False
        try:
            with conn_sem:
                conn = get_raw_pyodbc_conn(autocommit=True, timeout=15)
                cur = conn.cursor()
                spid = cur.execute("SELECT @@SPID").fetchone()[0]

            reached_barrier = True
            barrier.wait(timeout=20)
            t0 = time.perf_counter()
            hit_ts = cur.execute("SELECT CONVERT(VARCHAR(23), SYSDATETIME(), 121)").fetchone()[0]
            cur.execute(
                "EXEC booking.usp_CreateBooking @BranchID=?, @GuestName=?, @GuestPhone=?, @SlotsJson=?",
                (body.branch_id, label, phone, slots_json),
            )
            cols = [c[0] for c in cur.description]
            row = cur.fetchone()
            ms = round((time.perf_counter() - t0) * 1000, 2)
            return {
                "worker": label, "spid": spid, "hit_timestamp": hit_ts,
                "status": "SUCCESS", "http_equivalent": 201, "error_code": "CREATED_201",
                "elapsed_ms": ms,
                "data": row_to_dict(cols, tuple(row)),
            }
        except (pyodbc.Error, threading.BrokenBarrierError) as exc:
            if not reached_barrier:
                barrier.abort()
            ms = round((time.perf_counter() - t0) * 1000, 2) if "t0" in locals() else 0.0
            raw_err = str(exc)
            code = "BARRIER_ABORTED" if isinstance(exc, threading.BrokenBarrierError) else _extract_demo_sql_code(raw_err)
            return {
                "worker": label, "spid": spid, "hit_timestamp": hit_ts,
                "status": "BLOCKED", "http_equivalent": 409, "error_code": code,
                "elapsed_ms": ms,
                "sql_error": raw_err[:220],
            }
        except Exception as exc:
            if not reached_barrier:
                barrier.abort()
            ms = round((time.perf_counter() - t0) * 1000, 2) if "t0" in locals() else 0.0
            return {
                "worker": label, "spid": spid, "hit_timestamp": hit_ts,
                "status": "BLOCKED", "http_equivalent": 500, "error_code": "WORKER_ERROR",
                "elapsed_ms": ms,
                "sql_error": str(exc)[:220],
            }
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    with ThreadPoolExecutor(max_workers=n) as pool:
        futures = [pool.submit(worker, i) for i in range(1, n + 1)]
        results = [f.result() for f in futures]

    latencies = [r["elapsed_ms"] for r in results]
    return {
        "target": {"branch_id": body.branch_id, "court_id": body.court_id, "play_date": body.play_date.isoformat(), "slot_id": body.slot_id, "bot_count": n},
        "summary": {
            "bot_count": n,
            "unique_spids": len({r["spid"] for r in results if r["spid"] is not None}),
            "winners": sum(1 for r in results if r["status"] == "SUCCESS"),
            "blocked": sum(1 for r in results if r["status"] == "BLOCKED"),
            "min_ms": min(latencies) if latencies else 0,
            "avg_ms": round(sum(latencies) / len(latencies), 2) if latencies else 0,
            "max_ms": max(latencies) if latencies else 0,
        },
        "results": sorted(results, key=lambda r: (0 if r["status"] == "SUCCESS" else 1, r["elapsed_ms"])),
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
