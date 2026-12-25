-- =====================================================================
-- 05_utility_permits_over_time.sql
-- Question: has the time to issue Utility permits changed since 2023?
--
-- Why "share issued within 30 days" instead of the median or average:
-- recent applications that are still waiting have no issue date yet, so
-- they are missing from median/average calculations, which makes recent
-- periods look faster than they are. Counting "issued within 30 days"
-- avoids this as long as every application counted has had at least
-- 30 days to be issued. Applications filed less than 30 days before the
-- last date in the data (2026-12-18) are left out.
-- Applications that were never issued count as "not within 30 days".
-- =====================================================================

-- Q1. Utility permits: share issued within 30 days, by application year.
WITH snapshot AS (
    SELECT MAX(application_date) AS last_date FROM permits
),
eligible AS (
    SELECT p.*
    FROM permits AS p, snapshot AS s
    WHERE p.permit_type = 'Utility'
      AND JULIANDAY(s.last_date) - JULIANDAY(p.application_date) >= 30
)
SELECT
    application_year,
    COUNT(*) AS applications,
    SUM(days_to_issue IS NOT NULL AND days_to_issue <= 30) AS issued_within_30_days,
    ROUND(100.0 * SUM(days_to_issue IS NOT NULL AND days_to_issue <= 30) / COUNT(*), 1)
        AS pct_issued_within_30_days
FROM eligible
GROUP BY application_year
ORDER BY application_year;

-- Q2. Same measure for every permit type, to see whether the change is
--     specific to Utility permits. Complaint records are excluded because
--     they never carry an issue date.
WITH snapshot AS (
    SELECT MAX(application_date) AS last_date FROM permits
),
eligible AS (
    SELECT p.*
    FROM permits AS p, snapshot AS s
    WHERE p.permit_type <> 'Complaint'
      AND JULIANDAY(s.last_date) - JULIANDAY(p.application_date) >= 30
)
SELECT
    permit_type,
    ROUND(100.0 * SUM(application_year = 2023 AND days_to_issue <= 30)
          / SUM(application_year = 2023), 1) AS pct_2023,
    ROUND(100.0 * SUM(application_year = 2024 AND days_to_issue <= 30)
          / SUM(application_year = 2024), 1) AS pct_2024,
    ROUND(100.0 * SUM(application_year = 2025 AND days_to_issue <= 30)
          / SUM(application_year = 2025), 1) AS pct_2025,
    ROUND(100.0 * SUM(application_year = 2026 AND days_to_issue <= 30)
          / SUM(application_year = 2026), 1) AS pct_2026
FROM eligible
GROUP BY permit_type
ORDER BY pct_2023;

-- Q3. Utility permits by quarter: median days to issue (issued permits
--     only, so recent quarters can look faster than they will end up).
WITH u AS (
    SELECT
        application_year || 'Q' || ((CAST(STRFTIME('%m', application_date) AS INTEGER) + 2) / 3) AS quarter,
        days_to_issue
    FROM permits
    WHERE permit_type = 'Utility'
),
ordered AS (
    SELECT quarter, days_to_issue,
           ROW_NUMBER() OVER (PARTITION BY quarter ORDER BY days_to_issue) AS rn,
           COUNT(days_to_issue) OVER (PARTITION BY quarter)               AS n
    FROM u
    WHERE days_to_issue IS NOT NULL
),
medians AS (
    SELECT quarter, AVG(days_to_issue) AS median_days
    FROM ordered
    WHERE rn IN ((n + 1) / 2, (n + 2) / 2)
    GROUP BY quarter
)
SELECT u.quarter, COUNT(*) AS applications, m.median_days
FROM u
JOIN medians AS m ON m.quarter = u.quarter
GROUP BY u.quarter
ORDER BY u.quarter;
