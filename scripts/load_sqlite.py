#!/usr/bin/env python3
"""
Load the permit extract into a SQLite database and run the cleaning script.

Usage:
    python3 scripts/load_sqlite.py            # builds data/permits.db
    sqlite3 data/permits.db < sql/02_data_quality_checks.sql

Standard library only.
"""
import csv
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXTRACT = ROOT / "data" / "building_permit_applications_extract.csv"
DB = ROOT / "data" / "permits.db"
CLEAN_SQL = ROOT / "sql" / "01_clean.sql"


def main() -> None:
    if DB.exists():
        DB.unlink()  # always start from a fresh database
    con = sqlite3.connect(DB)
    con.execute(
        """
        CREATE TABLE raw_permits (
            object_id         INTEGER,
            permit_number     TEXT,
            permit_type       TEXT,
            construction_type TEXT,
            work_type         TEXT,
            application_date  TEXT,
            issue_date        TEXT,
            final_date        TEXT,
            status            TEXT,
            zip               TEXT
        )
        """
    )
    with EXTRACT.open(newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
        assert header[0] == "OBJECTID", header
        rows = [tuple(v if v != "" else None for v in row) for row in reader]
    con.executemany("INSERT INTO raw_permits VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
    con.commit()
    print(f"Loaded {len(rows):,} rows into raw_permits")

    con.executescript(CLEAN_SQL.read_text(encoding="utf-8"))
    n = con.execute("SELECT COUNT(*) FROM permits").fetchone()[0]
    print(f"Built permits table: {n:,} distinct permits")
    con.close()
    print(f"Database: {DB}")


if __name__ == "__main__":
    main()
