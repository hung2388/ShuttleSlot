"""
ShuttleSlot — One-Command Hard Harness Gate Runner (G1 -> G2 -> G3 -> G4)
Usage:
    python scripts/verify_gates.py
    python scripts/verify_gates.py --with-team
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent


def run_gate(name: str, cmd: list[str]) -> tuple[bool, float]:
    print(f"\n{'=' * 72}\n  RUNNING {name}: {' '.join(cmd)}\n{'=' * 72}", flush=True)
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, cwd=ROOT_DIR)
    elapsed = round(time.perf_counter() - t0, 2)
    ok = proc.returncode == 0
    print(f"  --> {name}: {'PASS' if ok else 'FAIL'} ({elapsed}s)", flush=True)
    return ok, elapsed


def main() -> int:
    parser = argparse.ArgumentParser(description="ShuttleSlot Hard Harness Gate Verifier")
    parser.add_argument("--with-team", action="store_true", help="Include Member B & C SQL scripts in G1")
    args = parser.parse_args()

    py = sys.executable
    g1_cmd = [py, "db/run_sql.py", "--reset"] + (["--with-team"] if args.with_team else [])

    gates = [
        ("GATE G1 (DB Clean Rebuild & Object Counts)", g1_cmd),
        ("GATE G2 (DB Contracts, Concurrency & Role DENY)", [py, "-m", "pytest", "tests/test_db_contracts.py", "-v"]),
        ("GATE G1-REBUILD (Clean DB before API E2E)", g1_cmd),
        ("GATE G3 (API E2E, RBAC & DB Lab Demo)", [py, "-m", "pytest", "tests/test_api_flows.py", "-v"]),
        ("GATE G4 (Core UI Smoke & Zero-404)", [py, "-m", "pytest", "tests/test_ui_smoke.py", "-v"]),
    ]

    summary: list[tuple[str, bool, float]] = []
    for name, cmd in gates:
        ok, elapsed = run_gate(name, cmd)
        summary.append((name, ok, elapsed))
        if not ok:
            print(f"\n[CIRCUIT BREAKER] Stopped at failed gate: {name}", file=sys.stderr)
            return 1

    print(f"\n{'=' * 72}\n  ALL HARD HARNESS GATES PASSED!\n{'=' * 72}")
    for name, ok, elapsed in summary:
        print(f"  [PASS] {name:<50} {elapsed:>6.2f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
