#!/usr/bin/env python3
"""
Run every analysis query against data/permits.db and save the results as
CSV files in output/ (one file per query, numbered in the order they appear).

Usage:
    python3 scripts/load_sqlite.py
    python3 scripts/run_queries.py

Standard library only.
"""
import csv
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "permits.db"
SQL_DIR = ROOT / "sql"
OUT_DIR = ROOT / "output"


def split_statements(sql: str) -> list[str]:
    """Split a script into statements, ignoring semicolons inside comments."""
    statements, buf = [], ""
    for line in sql.splitlines(keepends=True):
        buf += line
        if sqlite3.complete_statement(buf):
            statements.append(buf.strip())
            buf = ""
    return [s for s in statements if s and not all(
        l.strip().startswith("--") or not l.strip() for l in s.splitlines())]


def main() -> None:
    if not DB.exists():
        raise SystemExit("data/permits.db not found. Run scripts/load_sqlite.py first.")
    OUT_DIR.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    for path in sorted(SQL_DIR.glob("*.sql")):
        if path.name.startswith("01_"):
            continue  # cleaning already ran in load_sqlite.py
        n = 0
        for stmt in split_statements(path.read_text(encoding="utf-8")):
            cur = con.execute(stmt)
            if cur.description is None:
                continue
            n += 1
            out = OUT_DIR / f"{path.stem}_q{n}.csv"
            with out.open("w", newline="", encoding="utf-8") as f:
                w = csv.writer(f, lineterminator="\n")
                w.writerow([d[0] for d in cur.description])
                w.writerows(cur.fetchall())
            print(f"{out.relative_to(ROOT)}")
    con.close()


if __name__ == "__main__":
    main()
