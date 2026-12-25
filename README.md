# Virginia Beach Building Permits: Volume and Time to Issue

**Question:** How many building permit applications does the City of Virginia Beach receive, how long do they take to be issued, and which kinds of permits take longest?

The project uses the city's public **Building Permits Applications** dataset: 115,072 rows covering applications from **January 1, 2023 to December 18, 2026**. After cleaning, that is **112,679 distinct permits**. The work is done in SQLite and in an Excel workbook whose summary numbers are live formulas.

A one-page version is in [`summary.pdf`](summary.pdf).

## Key findings

1. **Application volume rose slowly.** Counting January 1 to December 18 of each year so the years match, applications went from **26,644 in 2023** to **28,888 in 2026**, up **2,244 (8.4%)**. The full calendar years were 27,201 (2023), 27,816 (2024) and 28,774 (2025).
2. **Most permits are issued quickly.** Of the **110,338** permits with an issue date, the median time from application to issue was **1 day** and the average was **7.7 days**. **40.5%** were issued the same day and **80.1%** within 7 days.
3. **Utility permits took longest.** Their median was **12 days**, compared with 4 for Fire, 3 for Building and 1 or less for most other types.
4. **Commercial and new building permits took longer than residential ones.** The median was **15 days** for commercial building permits (4,142 issued) and **2 days** for residential building permits (18,406 issued). Building permits for new construction had a median of **29 days** (1,218 issued).
5. **Utility permits were issued faster over time.** The share of Utility applications issued within 30 days rose from **64.0% in 2023** (1,027 of 1,604) to **87.9% in 2025** (1,691 of 1,924), and was **87.3% in 2026** (1,770 of 2,028). Other large permit types stayed between about 85% and 100% over the same years. The data does not say why this changed.

![Utility permits issued within 30 days, by application year](charts/utility_issued_within_30_days.png)

![Median days from application to issue, by permit type](charts/median_days_to_issue_by_type.png)

## How it was done

1. **Download and trim.** `scripts/prepare_data.py` downloads the city's CSV and keeps the columns used here. It drops `CreatedBy` (user account names), the free-text work description, street address, unit, parcel id, city and state. The trimmed file is included in `data/`.
2. **Load and clean in SQL.** `scripts/load_sqlite.py` loads the file into SQLite and runs [`sql/01_clean.sql`](sql/01_clean.sql), which builds one row per permit.
3. **Analyze in SQL.** The other files in [`sql/`](sql/) check data quality, then measure volume, time to issue, and Utility permits over time. They use CTEs, a self-join, and window functions (`LAG`, `RANK`, `ROW_NUMBER`).
4. **Workbook.** `scripts/build_workbook.py` writes [`virginia_beach_permits.xlsx`](virginia_beach_permits.xlsx).
5. **Charts.** `scripts/make_charts.py` draws the PNG charts (needs matplotlib).

### Workbook contents

| Sheet | What it shows |
| --- | --- |
| Summary | Key numbers, the like-for-like yearly comparison, building permit timing, Utility permits within 30 days |
| Volume | Permits by year and type, change by type from 2023 to 2025, monthly counts |
| Time to Issue | Median, average and shares by permit type; share issued within 30 days by year |
| Charts | Three native Excel charts |
| Permits | All 112,679 cleaned permits, with formula columns for year, days to issue and follow-up days |
| Notes | Definitions, cleaning rules, limits, source and disclaimer |

The summary sheets use `COUNTIFS`, `SUM`, `AVERAGE`, `AVERAGEIFS`, `SUMPRODUCT`, `MEDIAN` and conditional `MEDIAN(IF(...))` formulas, so they recalculate from the Permits sheet.

## Data quality notes and limits

- **Repeated permit numbers.** 1,167 permit numbers appear on more than one row (2,393 extra rows). The repeated rows differ only in location fields, so each is one permit covering several locations. The analysis counts distinct permits, not rows.
- **Partial year.** The data ends on **December 18, 2026**, so 2026 is not a full year. Year comparisons with 2026 use January 1 to December 18 of each year.
- **Status labels changed.** "Closed" was the usual finished status in 2023 and 2024. From late 2025, "Final" replaced it. "Ready to Issue" also appears with two capitalizations. Status is not compared across years.
- **Complaint records** (2,325) never have an issue date, so they are left out of time-to-issue results. 16 other permits also have no issue date.
- **Recent applications.** Permits still waiting have no issue date, which can make recent periods look faster. The Utility comparison therefore counts the share issued within 30 days and only includes applications filed at least 30 days before December 18, 2026.
- **Missing values.** Construction type is blank for 25,573 permits (types such as Utility, Fire and Moving and Hauling). Work type is filled in only for Building permits. ZIP is missing for 16,576 permits, mostly Moving and Hauling and Elevator, so ZIP is not used for findings.
- **Date errors.** 27 permits have a final date before the issue date. Final dates are not used in the findings.
- **Calendar days.** Days to issue are calendar days, including weekends.
- **No causes.** The data shows patterns, not reasons. Nothing here explains why Utility permits got faster or why commercial permits take longer.
- **Snapshot.** The city updates this dataset, so a later download may give slightly different numbers.

## Source and license

- **Source:** City of Virginia Beach Open Data Portal, *Building Permits Applications*, published by the Planning Department.
  - Dataset page: <https://data.virginiabeach.gov/maps/15292e05ab3a42d5984e6033b2f6a6d4>
  - CSV download: <https://data.virginiabeach.gov/api/download/v1/items/15292e05ab3a42d5984e6033b2f6a6d4/csv?layers=0>
- **Retrieved:** December 24, 2026. 115,072 rows. Application dates from 2023-01-01 to 2026-12-18.
- **Terms:** The city publishes the data as publicly available under its site Terms of Use, with no warranty. The copy here has been modified (columns removed). See [data/SOURCE.md](data/SOURCE.md) for details and the required disclaimer.

> The data made available here has been modified for use from its original source, which is the City of Virginia Beach. Neither the City of Virginia Beach nor the Office of the Chief Information Officer (CIO) makes any claims as to the completeness, timeliness, accuracy or content of any data contained in this application; makes any representation of any kind, including, but not limited to, warranty of the accuracy or fitness for a particular use; nor are any such warranties to be implied or inferred with respect to the information or data furnished herein. The data is subject to change as modifications and updates are complete. It is understood that the information contained in the web feed is being used at one's own risk.

The code in this repository is under the [MIT License](LICENSE). The license does not cover the city's data.

## Reproduce

Needs Python 3.9+ with the standard library, and SQLite 3.25+ (included with Python). The workbook script needs `openpyxl`; the chart script needs `matplotlib`.

```bash
# optional: download a fresh copy from the city and rebuild the extract
python3 scripts/prepare_data.py

# build the SQLite database and clean the data
python3 scripts/load_sqlite.py

# run every analysis query and save results to output/
python3 scripts/run_queries.py

# build the Excel workbook
pip install openpyxl
python3 scripts/build_workbook.py

# draw the charts
pip install matplotlib
python3 scripts/make_charts.py
```

## Files

```
data/building_permit_applications_extract.csv   trimmed source data (115,072 rows)
data/SOURCE.md                                  source, retrieval details, terms
sql/01_clean.sql                                cleaning: one row per permit
sql/02_data_quality_checks.sql                  duplicates, missing values, date and status checks
sql/03_application_volume.sql                   yearly, monthly and by-type counts
sql/04_time_to_issue.sql                        days from application to issue
sql/05_utility_permits_over_time.sql            Utility permits issued within 30 days
scripts/                                        Python scripts for each step
charts/                                         PNG charts
virginia_beach_permits.xlsx                     Excel workbook
summary.pdf                                     one-page summary
```
