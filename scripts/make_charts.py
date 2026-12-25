#!/usr/bin/env python3
"""
Make the PNG charts in charts/ from the cleaned SQLite table.

Usage:
    python3 scripts/load_sqlite.py
    python3 scripts/make_charts.py

Needs matplotlib (pip install matplotlib). The SQL queries and the Excel
workbook do not need it.
"""
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter, PercentFormatter  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "permits.db"
CHARTS = ROOT / "charts"

NAVY = "#1F3A5F"
TEAL = "#2A7F8E"
ORANGE = "#D9822B"
GREY = "#6B7280"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#9CA3AF",
    "axes.titleweight": "bold",
    "axes.titlesize": 14,
    "axes.titlecolor": NAVY,
    "figure.dpi": 150,
})

SOURCE = "Source: City of Virginia Beach Open Data Portal, Building Permits Applications (retrieved Dec 24, 2026)."


def monthly(con):
    rows = con.execute(
        "SELECT application_month, COUNT(*) FROM permits GROUP BY 1 ORDER BY 1").fetchall()
    labels = [r[0] for r in rows]
    values = [r[1] for r in rows]
    fig, ax = plt.subplots(figsize=(10, 5))
    x = range(len(values))
    # The last month is partial, so draw it separately.
    ax.plot(list(x)[:-1], values[:-1], color=NAVY, linewidth=2.2, marker="o", markersize=3.5)
    ax.plot(list(x)[-2:], values[-2:], color=NAVY, linewidth=2.2, linestyle="--")
    ax.plot([len(values) - 1], [values[-1]], marker="o", color="white",
            markeredgecolor=NAVY, markersize=6, markeredgewidth=2)
    ax.annotate("Dec 2026\n(through Dec 18)", (len(values) - 1, values[-1]),
                textcoords="offset points", xytext=(-12, -38), ha="right", color=GREY, fontsize=9)
    ticks = [i for i, m in enumerate(labels) if m.endswith("-01") or m.endswith("-07")]
    ax.set_xticks(ticks)
    ax.set_xticklabels([labels[i] for i in ticks])
    ax.set_ylim(0, max(values) * 1.15)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(v):,}"))
    ax.set_ylabel("Permit applications")
    ax.grid(axis="y", color="#E5E7EB")
    ax.set_title("Virginia Beach permit applications per month, Jan 2023 - Dec 2026", loc="left")
    fig.text(0.01, 0.01, SOURCE, fontsize=8, color=GREY)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(CHARTS / "monthly_applications.png")
    plt.close(fig)


def median_by_type(con):
    rows = con.execute(
        """
        WITH ordered AS (
            SELECT permit_type, days_to_issue,
                   ROW_NUMBER() OVER (PARTITION BY permit_type ORDER BY days_to_issue) AS rn,
                   COUNT(*)     OVER (PARTITION BY permit_type)                       AS n
            FROM permits
            WHERE days_to_issue IS NOT NULL
        ),
        med AS (
            SELECT permit_type, AVG(days_to_issue) AS median_days
            FROM ordered WHERE rn IN ((n + 1) / 2, (n + 2) / 2)
            GROUP BY permit_type
        )
        SELECT m.permit_type, m.median_days, COUNT(*) AS issued
        FROM med m JOIN permits p ON p.permit_type = m.permit_type AND p.days_to_issue IS NOT NULL
        GROUP BY m.permit_type
        ORDER BY m.median_days ASC, issued ASC
        """
    ).fetchall()
    names = [r[0] for r in rows]
    meds = [r[1] for r in rows]
    counts = [r[2] for r in rows]
    colors = [ORANGE if n == "Utility" else TEAL for n in names]
    fig, ax = plt.subplots(figsize=(10, 5.6))
    bars = ax.barh(names, meds, color=colors)
    for b, m, c in zip(bars, meds, counts):
        ax.text(b.get_width() + 0.15, b.get_y() + b.get_height() / 2,
                f"{m:g} days  ({c:,} issued)", va="center", fontsize=9.5, color="#111827")
    ax.set_xlim(0, max(meds) * 1.45)
    ax.set_xlabel("Median calendar days from application to issue")
    ax.grid(axis="x", color="#E5E7EB")
    ax.set_title("Utility permits had the longest median time to issue", loc="left")
    fig.text(0.01, 0.01, SOURCE + " Complaint records have no issue date.", fontsize=8, color=GREY)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(CHARTS / "median_days_to_issue_by_type.png")
    plt.close(fig)


def utility_30(con):
    rows = con.execute(
        """
        WITH snapshot AS (SELECT MAX(application_date) AS last_date FROM permits)
        SELECT p.application_year, COUNT(*),
               100.0 * SUM(p.days_to_issue IS NOT NULL AND p.days_to_issue <= 30) / COUNT(*)
        FROM permits p, snapshot s
        WHERE p.permit_type = 'Utility'
          AND JULIANDAY(s.last_date) - JULIANDAY(p.application_date) >= 30
        GROUP BY p.application_year ORDER BY p.application_year
        """
    ).fetchall()
    years = [str(r[0]) for r in rows]
    pcts = [r[2] / 100 for r in rows]
    counts = [r[1] for r in rows]
    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.bar(years, pcts, color=[NAVY, NAVY, NAVY, TEAL], width=0.62)
    for b, p, c in zip(bars, pcts, counts):
        ax.text(b.get_x() + b.get_width() / 2, p + 0.015, f"{p:.1%}", ha="center",
                fontsize=12, fontweight="bold", color=NAVY)
        ax.text(b.get_x() + b.get_width() / 2, 0.03, f"n = {c:,}", ha="center",
                fontsize=9, color="white")
    ax.set_ylim(0, 1.0)
    ax.yaxis.set_major_formatter(PercentFormatter(1.0))
    ax.set_ylabel("Share issued within 30 days")
    ax.grid(axis="y", color="#E5E7EB")
    ax.set_axisbelow(True)
    ax.set_title("Utility permits issued within 30 days, by application year", loc="left")
    fig.text(0.01, 0.035, "Only applications filed at least 30 days before Dec 18, 2026 are counted.",
             fontsize=8, color=GREY)
    fig.text(0.01, 0.01, SOURCE, fontsize=8, color=GREY)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(CHARTS / "utility_issued_within_30_days.png")
    plt.close(fig)


def main():
    CHARTS.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    monthly(con)
    median_by_type(con)
    utility_30(con)
    con.close()
    for p in sorted(CHARTS.glob("*.png")):
        print(p.relative_to(ROOT))


if __name__ == "__main__":
    main()
