#!/usr/bin/env python3
"""
Download the City of Virginia Beach "Building Permits Applications" CSV and
write the trimmed extract used by this project.

The extract keeps one row per source record but drops columns that are not
needed for the analysis, including columns that can identify people or
places: CreatedBy (the user account that created the record), WorkDesc
(free-text description), StreetAddress, AddressUnit and GPIN (parcel id).
City and State are dropped because they add no information.

Usage:
    python3 scripts/prepare_data.py            # download, then write the extract
    python3 scripts/prepare_data.py raw.csv    # use a CSV you already downloaded

Standard library only.
"""
import csv
import hashlib
import io
import sys
import urllib.request
from pathlib import Path

SOURCE_URL = (
    "https://data.virginiabeach.gov/api/download/v1/items/"
    "15292e05ab3a42d5984e6033b2f6a6d4/csv?layers=0"
)
KEEP = [
    "OBJECTID", "PermitNumber", "PermitType", "ConstructionType", "WorkType",
    "ApplicationDate", "IssueDate", "FinalDate", "Status", "Zip",
]
OUT = Path(__file__).resolve().parent.parent / "data" / "building_permit_applications_extract.csv"


def main() -> None:
    if len(sys.argv) > 1:
        raw = Path(sys.argv[1]).read_bytes()
        print(f"Read {sys.argv[1]}")
    else:
        print(f"Downloading {SOURCE_URL}")
        with urllib.request.urlopen(SOURCE_URL, timeout=120) as resp:
            raw = resp.read()
    print(f"Source file: {len(raw):,} bytes, sha256 {hashlib.sha256(raw).hexdigest()}")

    text = raw.decode("utf-8-sig")  # the city's file starts with a byte-order mark
    reader = csv.DictReader(io.StringIO(text))
    missing = [c for c in KEEP if c not in reader.fieldnames]
    if missing:
        sys.exit(f"Source file is missing expected columns: {missing}")

    rows = 0
    with OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(KEEP)
        for row in reader:
            writer.writerow([row[c] for c in KEEP])
            rows += 1
    print(f"Wrote {rows:,} rows to {OUT}")
    print(f"Extract sha256 {hashlib.sha256(OUT.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
