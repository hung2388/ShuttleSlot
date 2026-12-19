"""
ShuttleSlot SQL Server Runner & Gate G1 Verifier.

Usage:
    python db/run_sql.py --reset
    python db/run_sql.py --reset --with-team
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path
from dotenv import load_dotenv
import pyodbc

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_DIR = ROOT_DIR / "db"

CORE_SCRIPTS = [
    "00_create_db.sql",
    "01_schemas_and_tables.sql",
    "02_constraints_and_indexes.sql",
    "03_functions.sql",
    "04_views.sql",
    "05_stored_procedures.sql",
    "06_triggers.sql",
    "07_security_roles.sql",
    "08a_core_seed.sql",
]

TEAM_SCRIPTS = [
    "04b_views_reporting_c.sql",
    "08b_extra_sample_data.sql",
    "tests/test_constraints.sql",
]


def get_connection_string(database: str = "master") -> str:
    load_dotenv(ROOT_DIR / ".env")
    driver = os.getenv("DB_DRIVER", "ODBC Driver 18 for SQL Server")
    server = os.getenv("DB_SERVER", r".\SQLEXPRESS")
    trusted = os.getenv("DB_TRUSTED_CONNECTION", "true").lower() == "true"
    trust_cert = os.getenv("DB_TRUST_SERVER_CERTIFICATE", "true").lower() == "true"

    parts = [
        f"DRIVER={{{driver}}}",
        f"SERVER={server}",
        f"DATABASE={database}",
    ]
    if trusted:
        parts.append("Trusted_Connection=yes")
    else:
        parts.append(f"UID={os.getenv('DB_USER', 'sa')}")
        parts.append(f"PWD={os.getenv('DB_PASSWORD', '')}")
    if trust_cert:
        parts.append("TrustServerCertificate=yes")
    return ";".join(parts) + ";"


def split_go_batches(sql_text: str) -> list[str]:
    batches = re.split(r"(?im)^\s*GO\s*(?:--.*)?$", sql_text)
    return [b.strip() for b in batches if b.strip()]


def run_sql_file(conn: pyodbc.Connection, filepath: Path) -> None:
    print(f"  -> Running {filepath.relative_to(ROOT_DIR)} ...", flush=True)
    sql_text = filepath.read_text(encoding="utf-8")
    batches = split_go_batches(sql_text)
    cur = conn.cursor()
    for idx, batch in enumerate(batches, start=1):
        try:
            cur.execute(batch)
            while cur.nextset():
                pass
        except Exception as exc:
            print(f"\n[FAIL] Error in {filepath.name} (batch #{idx}):\n{exc}", file=sys.stderr)
            raise
    cur.close()


def verify_g1_counts(conn: pyodbc.Connection) -> bool:
    cur = conn.cursor()
    checks = [
        ("Schemas (6 domain)", "SELECT COUNT(*) FROM sys.schemas WHERE name IN ('org','customer','booking','pos','analytics','audit')", 6),
        ("Base Tables (27 + 1 History)", "SELECT COUNT(*) FROM sys.tables WHERE is_ms_shipped = 0", 28),
        ("Functions (6)", "SELECT COUNT(*) FROM sys.objects WHERE type IN ('FN','IF','TF') AND is_ms_shipped = 0", 6),
        ("Views (>=5)", "SELECT COUNT(*) FROM sys.views WHERE is_ms_shipped = 0", 5),
        ("Indexed View CIX", "SELECT COUNT(*) FROM sys.indexes WHERE name = 'CIX_vw_BranchDailyRevenue'", 1),
        ("Stored Procedures (11)", "SELECT COUNT(*) FROM sys.procedures WHERE is_ms_shipped = 0", 11),
        ("Triggers (6)", "SELECT COUNT(*) FROM sys.triggers WHERE is_ms_shipped = 0", 6),
        ("SQL Roles (4)", "SELECT COUNT(*) FROM sys.database_principals WHERE type = 'R' AND name LIKE 'role_%'", 4),
    ]
    all_ok = True
    print("\n=== GATE G1 OBJECT VERIFICATION ===")
    for label, query, expected_min in checks:
        actual = cur.execute(query).fetchone()[0]
        ok = actual >= expected_min if ">=" in label else actual == expected_min
        status = "PASS" if ok else "FAIL"
        print(f"  [{status}] {label}: actual={actual} (expected {expected_min})")
        if not ok:
            all_ok = False
    cur.close()
    return all_ok


def main() -> int:
    parser = argparse.ArgumentParser(description="ShuttleSlot SQL Server Runner")
    parser.add_argument("--reset", action="store_true", help="Drop and recreate ShuttleSlotDB from 00..08a")
    parser.add_argument("--with-team", action="store_true", help="Also run Member B & C scripts if present")
    args = parser.parse_args()

    scripts = list(CORE_SCRIPTS) if args.reset else CORE_SCRIPTS[1:]
    if args.with_team:
        for rel in TEAM_SCRIPTS:
            if (DB_DIR / rel).exists():
                scripts.append(rel)

    print("=== SHUTTLESLOT DB BUILD (GATE G1) ===")
    # Execute 00_create_db.sql against master with autocommit=True
    if scripts and scripts[0] == "00_create_db.sql":
        conn_master = pyodbc.connect(get_connection_string("master"), autocommit=True)
        try:
            run_sql_file(conn_master, DB_DIR / "00_create_db.sql")
        finally:
            conn_master.close()
        scripts = scripts[1:]

    db_name = os.getenv("DB_NAME", "ShuttleSlotDB")
    conn = pyodbc.connect(get_connection_string(db_name), autocommit=True)
    try:
        for rel in scripts:
            run_sql_file(conn, DB_DIR / rel)
        ok = verify_g1_counts(conn)
    finally:
        conn.close()

    if not ok:
        print("\n[GATE G1 FAILED]", file=sys.stderr)
        return 1
    print("\n[GATE G1 PASSED] ShuttleSlotDB is built and verified cleanly!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
