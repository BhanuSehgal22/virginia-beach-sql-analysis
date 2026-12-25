-- =====================================================================
-- 01_clean.sql
-- Turns the raw extract (raw_permits) into one clean row per permit (permits).
-- Run by scripts/load_sqlite.py. Written for SQLite 3.25 or newer.
--
-- Cleaning decisions, and why:
--   1. The source has 115,072 rows but only 112,679 distinct permit numbers.
--      When a permit number repeats, the rows differ only in location fields
--      (ZIP, and in the original file the street address and parcel id).
--      Every other field is identical. So a repeated permit number is one
--      permit that covers more than one location, not a second permit.
--      Counting rows would over-count permits, so the analysis counts
--      distinct permits.
--   2. ZIP for a permit = the ZIP that appears on the most rows for that
--      permit. Ties go to the lowest ZIP. Blank ZIPs are ignored unless the
--      permit has no ZIP at all. 52 permits list two different ZIPs.
--   3. Blank text becomes NULL.
--   4. Dates arrive as text 'YYYY/MM/DD' and are stored as 'YYYY-MM-DD'.
--   5. Status 'Ready To Issue' and 'Ready to Issue' are the same status
--      written two ways; both become 'Ready to Issue'.
--   6. Days to issue = issue date minus application date, in calendar days.
--      NULL when the permit has no issue date (all Complaint records, plus
--      16 others).
-- =====================================================================

DROP TABLE IF EXISTS permits;
DROP TABLE IF EXISTS dataset_info;

-- Snapshot facts used by later queries.
CREATE TABLE dataset_info AS
SELECT
    COUNT(*)                    AS source_rows,
    COUNT(DISTINCT permit_number) AS distinct_permits,
    MIN(REPLACE(application_date, '/', '-')) AS first_application_date,
    MAX(REPLACE(application_date, '/', '-')) AS last_application_date
FROM raw_permits;

-- One row per permit number, with its location-independent fields.
CREATE TABLE permits AS
WITH one_row_per_permit AS (
    SELECT
        permit_number,
        MIN(permit_type)                          AS permit_type,
        NULLIF(MIN(construction_type), '')        AS construction_type,
        NULLIF(MIN(work_type), '')                AS work_type,
        REPLACE(MIN(application_date), '/', '-')  AS application_date,
        REPLACE(MIN(issue_date), '/', '-')        AS issue_date,
        REPLACE(MIN(final_date), '/', '-')        AS final_date,
        MIN(status)                               AS status,
        COUNT(*)                                  AS location_rows
    FROM raw_permits
    GROUP BY permit_number
),
zip_counts AS (
    SELECT permit_number, zip, COUNT(*) AS n
    FROM raw_permits
    WHERE zip IS NOT NULL
    GROUP BY permit_number, zip
),
zip_ranked AS (
    SELECT
        permit_number,
        zip,
        ROW_NUMBER() OVER (PARTITION BY permit_number ORDER BY n DESC, zip ASC) AS rn
    FROM zip_counts
)
SELECT
    p.permit_number,
    -- The four letters after the year in the permit number, e.g. 'BDRA'.
    SUBSTR(p.permit_number, 6, 4)                                   AS permit_code,
    p.permit_type,
    p.construction_type,
    p.work_type,
    CASE WHEN LOWER(p.status) = 'ready to issue' THEN 'Ready to Issue'
         ELSE p.status END                                          AS status,
    p.application_date,
    p.issue_date,
    p.final_date,
    CAST(STRFTIME('%Y', p.application_date) AS INTEGER)             AS application_year,
    STRFTIME('%Y-%m', p.application_date)                           AS application_month,
    z.zip,
    p.location_rows,
    CAST(JULIANDAY(p.issue_date) - JULIANDAY(p.application_date) AS INTEGER) AS days_to_issue,
    CAST(JULIANDAY(p.final_date) - JULIANDAY(p.issue_date) AS INTEGER)       AS days_issue_to_final
FROM one_row_per_permit AS p
LEFT JOIN zip_ranked AS z
       ON z.permit_number = p.permit_number AND z.rn = 1;

CREATE UNIQUE INDEX idx_permits_number ON permits (permit_number);
CREATE INDEX idx_permits_type ON permits (permit_type);
CREATE INDEX idx_permits_app_date ON permits (application_date);
