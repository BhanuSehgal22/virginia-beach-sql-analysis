-- =====================================================================
-- 02_data_quality_checks.sql
-- Checks run before trusting any result: duplicates, missing values,
-- impossible dates, category changes and partial periods.
-- =====================================================================

-- Q1. How many source rows vs distinct permits?
SELECT
    source_rows,
    distinct_permits,
    source_rows - distinct_permits AS extra_location_rows,
    first_application_date,
    last_application_date
FROM dataset_info;

-- Q2. Do repeated permit numbers ever disagree on anything except location?
--     Expected: 0 for every column.
WITH repeated AS (
    SELECT permit_number
    FROM raw_permits
    GROUP BY permit_number
    HAVING COUNT(*) > 1
)
SELECT
    COUNT(DISTINCT r.permit_number)                                   AS repeated_permit_numbers,
    SUM(x.permit_type       <> y.permit_type)                         AS permit_type_conflicts,
    SUM(COALESCE(x.construction_type, '') <> COALESCE(y.construction_type, '')) AS construction_type_conflicts,
    SUM(COALESCE(x.work_type, '')  <> COALESCE(y.work_type, ''))      AS work_type_conflicts,
    SUM(x.application_date  <> y.application_date)                    AS application_date_conflicts,
    SUM(COALESCE(x.issue_date, '') <> COALESCE(y.issue_date, ''))     AS issue_date_conflicts,
    SUM(COALESCE(x.final_date, '') <> COALESCE(y.final_date, ''))     AS final_date_conflicts,
    SUM(x.status            <> y.status)                              AS status_conflicts
FROM repeated AS r
JOIN raw_permits AS x ON x.permit_number = r.permit_number
JOIN raw_permits AS y ON y.permit_number = r.permit_number
                     AND y.object_id > x.object_id;

-- Q3. Missing values in the cleaned permit table.
SELECT
    COUNT(*)                                          AS permits,
    SUM(construction_type IS NULL)                    AS missing_construction_type,
    SUM(work_type IS NULL)                            AS missing_work_type,
    SUM(issue_date IS NULL)                           AS missing_issue_date,
    SUM(issue_date IS NULL AND permit_type = 'Complaint') AS missing_issue_date_complaints,
    SUM(final_date IS NULL)                           AS missing_final_date,
    SUM(zip IS NULL)                                  AS missing_zip
FROM permits;

-- Q4. Dates that cannot be right: a final date before the issue date,
--     or before the application date.
SELECT
    SUM(final_date < issue_date)       AS final_before_issue,
    SUM(final_date < application_date) AS final_before_application,
    SUM(issue_date < application_date) AS issue_before_application
FROM permits;

-- Q5. Status labels by application year. 'Closed' was the usual finished
--     status in 2023-2024; from late 2025 'Final' takes its place.
--     So status labels are not comparable across years.
SELECT
    application_year,
    SUM(status = 'Closed')  AS closed,
    SUM(status = 'Final')   AS final,
    SUM(status = 'Active')  AS active,
    SUM(status = 'Expired') AS expired,
    SUM(status = 'Void')    AS void,
    COUNT(*)                AS permits
FROM permits
GROUP BY application_year
ORDER BY application_year;

-- Q6. Status values that differ only by capitalisation.
SELECT status, COUNT(*) AS permits
FROM permits
WHERE LOWER(status) LIKE 'ready%'
GROUP BY status;

-- Q7. Is the last month complete? Applications per day in December 2026.
SELECT application_date, COUNT(*) AS permits
FROM permits
WHERE application_date >= '2026-12-01'
GROUP BY application_date
ORDER BY application_date DESC
LIMIT 10;

-- Q8. ZIP codes with very few permits, or codes that are not Virginia Beach
--     ZIP codes (234xx). These are left out of any ZIP ranking.
SELECT zip, COUNT(*) AS permits
FROM permits
WHERE zip IS NOT NULL
GROUP BY zip
HAVING COUNT(*) < 50
ORDER BY permits DESC, zip;
