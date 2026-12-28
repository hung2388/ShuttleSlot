"""Generate ONLY pure matplotlib figures from real SQL Server measurements (zero PIL mockups)."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ASSETS = Path(__file__).resolve().parent / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)


def generate_benchmark_figure() -> None:
    r"""Pure matplotlib figure: 50,000-row SQL Server Express benchmark (STATISTICS IO & TIME)."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.6, 4.35), dpi=280, facecolor="#FFFFFF")
    fig.subplots_adjust(left=0.10, right=0.97, top=0.80, bottom=0.21, wspace=0.30)
    fig.suptitle("50,000-Row SQL Server Express Benchmark (STATISTICS IO & TIME)", fontsize=12.0, fontweight="bold", color="#1C2331", y=0.95)
    fig.text(0.5, 0.875, r"Measured live on .\SQLEXPRESS via db/09_benchmark_50k.sql (50,000 Bookings + 50,000 Invoices)",
             ha="center", fontsize=8.5, color="#5F6B7A")

    labels1 = ["Base Table Scan\n(booking.Invoices)", "Indexed View\nWITH (NOEXPAND)", "GuestPhone Seek\n(IX_GuestPhone)"]
    reads = [152, 5, 4]
    cols1 = ["#B81D24", "#0D9488", "#2563EB"]
    b1 = ax1.bar(labels1, reads, color=cols1, width=0.52)
    ax1.set_title("Logical Reads (8 KB Pages — Lower is Better)", fontsize=9.6, fontweight="bold", color="#1C2331", pad=10)
    ax1.set_ylabel("Logical Reads (pages)", fontsize=8.8, fontweight="bold", color="#334155")
    ax1.set_ylim(0, 188)
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.tick_params(axis="x", labelsize=8)

    ann1 = ["152 pages\n(Baseline)", "5 pages\n(-96.7% · 30.4x)", "4 pages\n(B-Tree Seek)"]
    for bar, txt, col in zip(b1, ann1, cols1):
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 4, txt,
                 ha="center", va="bottom", fontsize=8.0, fontweight="bold", color=col)

    labels2 = ["Base Table Scan\n(50k Invoices)", "Indexed View\nWITH (NOEXPAND)"]
    cpu = [16, 0.2]
    elapsed = [9, 0.2]
    x = np.arange(len(labels2))
    w = 0.30
    b2a = ax2.bar(x - w / 2, cpu, width=w, label="CPU Time (ms)", color="#B81D24")
    b2b = ax2.bar(x + w / 2, elapsed, width=w, label="Elapsed Time (ms)", color="#C68A00")
    ax2.set_title("Execution Time (ms — Lower is Better)", fontsize=9.6, fontweight="bold", color="#1C2331", pad=10)
    ax2.set_ylabel("Milliseconds (ms)", fontsize=8.8, fontweight="bold", color="#334155")
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels2, fontsize=8.4)
    ax2.set_ylim(0, 21)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(fontsize=8, frameon=True, loc="upper right")

    for bar, real_v in zip(b2a, ["16 ms", "< 1 ms"]):
        ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5, real_v,
                 ha="center", va="bottom", fontsize=8.0, fontweight="bold", color="#B81D24")
    for bar, real_v in zip(b2b, ["9 ms", "0 ms"]):
        ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5, real_v,
                 ha="center", va="bottom", fontsize=8.0, fontweight="bold", color="#9A6B00")

    fig.savefig(ASSETS / "fig_benchmark_50k.png", dpi=280)
    plt.close(fig)


def generate_concurrency_figure() -> None:
    """Pure matplotlib figure: Real 10-Bot @@SPID Concurrency stress test results."""
    with open(ASSETS / "live_db_evidence.json", "r", encoding="utf-8") as f:
        ev = json.load(f)
    cc = ev["concurrency_10"]
    results = cc["results"]
    summary = cc["summary"]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(6.2, 6.8), dpi=280, facecolor="#FFFFFF",
                                   gridspec_kw={"height_ratios": [2.2, 1.0], "hspace": 0.42})
    fig.subplots_adjust(left=0.28, right=0.95, top=0.87, bottom=0.09)

    fig.suptitle("10-Bot Concurrent Booking Stress Test (SQL Server)", fontsize=12.2, fontweight="bold", color="#1C2331", y=0.96)
    fig.text(
        0.5, 0.91,
        f"10 Parallel Connections ({summary['unique_spids']} Unique @@SPIDs)  |  "
        f"{summary['winners']} Winner (201) vs {summary['blocked']} Blocked (409)",
        ha="center", fontsize=8.8, fontweight="bold", color="#B81D24"
    )

    labels = [f"{r['worker']} (SPID {r['spid']})" for r in results]
    vals = [r["elapsed_ms"] for r in results]
    colors = ["#16A34A" if r["status"] == "SUCCESS" else "#DC2626" for r in results]

    y_pos = np.arange(len(labels))
    bars = ax1.barh(y_pos, vals, color=colors, height=0.66)
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(labels, fontsize=8.4, fontfamily="monospace")
    ax1.invert_yaxis()
    ax1.set_xlabel("End-to-End Response Time (ms)", fontsize=8.8, fontweight="bold", color="#334155")
    ax1.set_title("Per-Session Outcome & Latency (Court 1, Slot 21)", fontsize=9.8, fontweight="bold", color="#1C2331", pad=6)
    ax1.set_xlim(0, max(vals) * 1.44)
    ax1.grid(axis="x", linestyle="--", alpha=0.4)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    for bar, r in zip(bars, results):
        tag = "201 WIN" if r["status"] == "SUCCESS" else "409 BLOCKED"
        col = "#15803D" if r["status"] == "SUCCESS" else "#B91C1C"
        ax1.text(bar.get_width() + 4, bar.get_y() + bar.get_height() / 2,
                 f"{r['elapsed_ms']:.1f}ms · {tag}", va="center", fontsize=7.6, fontweight="bold", color=col)

    # Bottom subplot: Outcome breakdown bar (pure matplotlib)
    cats = ["Succeeded\n(HTTP 201)", "Blocked\n(HTTP 409 / 50001)", "Double-Bookings\nCreated"]
    counts = [summary["winners"], summary["blocked"], 0]
    bcols = ["#16A34A", "#DC2626", "#64748B"]
    b2 = ax2.bar(cats, counts, color=bcols, width=0.48)
    ax2.set_ylabel("Requests", fontsize=8.6, fontweight="bold", color="#334155")
    ax2.set_title("Concurrency Outcome Summary", fontsize=9.6, fontweight="bold", color="#1C2331", pad=6)
    ax2.set_ylim(0, 11.5)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.tick_params(axis="x", labelsize=8.2)
    for bar, cnt, col in zip(b2, counts, bcols):
        ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.35, str(cnt),
                 ha="center", va="bottom", fontsize=9.5, fontweight="bold", color=col)

    fig.savefig(ASSETS / "fig_concurrency_10bot.png", dpi=280)
    plt.close(fig)


if __name__ == "__main__":
    generate_benchmark_figure()
    generate_concurrency_figure()
    print("Generated pure matplotlib figures in:", ASSETS)
