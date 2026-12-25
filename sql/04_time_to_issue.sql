-- =====================================================================
-- 04_time_to_issue.sql
-- Question: how long does it take for an application to be issued,
-- and which kinds of permits take longest?
-- days_to_issue = issue date - application date, in calendar days.
-- Complaint records never have an issue date, so they drop out of these
-- queries automatically.
-- =====================================================================

-- Q1. Overall time to issue.
SELECT
    COUNT(days_to_issue) AS issued_permits,
    ROUND(AVG(days_to_issue), 1) AS avg_days,
    SUM(days_to_issue = 0) AS same_day,
    ROUND(100.0 * SUM(days_to_issue = 0) / COUNT(days_to_issue), 1) AS pct_same_day,
    SUM(days_to_issue <= 7) AS within_7_days,
    ROUND(100.0 * SUM(days_to_issue <= 7) / COUNT(days_to_issue), 1) AS pct_within_7_days
FROM permits;

-- Q2. Median days to issue, overall. SQLite has no MEDIAN function, so the
--     middle value(s) are picked with ROW_NUMBER and COUNT window functions.
WITH ordered AS (
    SELECT
        days_to_issue,
        ROW_NUMBER() OVER (ORDER BY days_to_issue) AS rn,
        COUNT(*)     OVER ()                       AS n
    FROM permits
    WHERE days_to_issue IS NOT NULL
)
SELECT AVG(days_to_issue) AS median_days
FROM ordered
WHERE rn IN ((n + 1) / 2, (n + 2) / 2);

-- Q3. Time to issue by permit type: count, median, average, and share
--     issued within 7 days. Ranked from slowest to fastest median.
WITH ordered AS (
    SELECT
        permit_type,
        days_to_issue,
        ROW_NUMBER() OVER (PARTITION BY permit_type ORDER BY days_to_issue) AS rn,
        COUNT(*)     OVER (PARTITION BY permit_type)                       AS n
    FROM permits
    WHERE days_to_issue IS NOT NULL
),
medians AS (
    SELECT permit_type, AVG(days_to_issue) AS median_days
    FROM ordered
    WHERE rn IN ((n + 1) / 2, (n + 2) / 2)
    GROUP BY permit_type
),
stats AS (
    SELECT
        permit_type,
        COUNT(*) AS issued_permits,
        ROUND(AVG(days_to_issue), 1) AS avg_days,
        ROUND(100.0 * SUM(days_to_issue <= 7) / COUNT(*), 1) AS pct_within_7_days
    FROM permits
    WHERE days_to_issue IS NOT NULL
    GROUP BY permit_type
)
SELECT
    RANK() OVER (ORDER BY m.median_days DESC, s.avg_days DESC) AS slowest_rank,
    s.permit_type,
    s.issued_permits,
    m.median_days,
    s.avg_days,
    s.pct_within_7_days
FROM stats AS s
JOIN medians AS m ON m.permit_type = s.permit_type
ORDER BY slowest_rank;

-- Q4. Building permits only: commercial vs residential, and by work type.
WITH b AS (
    SELECT construction_type, COALESCE(work_type, '(blank)') AS work_type, days_to_issue
    FROM permits
    WHERE permit_type = 'Building' AND days_to_issue IS NOT NULL
),
ordered AS (
    SELECT construction_type, days_to_issue,
           ROW_NUMBER() OVER (PARTITION BY construction_type ORDER BY days_to_issue) AS rn,
           COUNT(*)     OVER (PARTITION BY construction_type)                       AS n
    FROM b
),
medians AS (
    SELECT construction_type, AVG(days_to_issue) AS median_days
    FROM ordered
    WHERE rn IN ((n + 1) / 2, (n + 2) / 2)
    GROUP BY construction_type
)
SELECT
    b.construction_type,
    COUNT(*) AS issued_permits,
    m.median_days,
    ROUND(AVG(b.days_to_issue), 1) AS avg_days,
    ROUND(100.0 * SUM(b.days_to_issue <= 7) / COUNT(*), 1) AS pct_within_7_days
FROM b
JOIN medians AS m ON m.construction_type = b.construction_type
GROUP BY b.construction_type
ORDER BY m.median_days DESC;

-- Q5. Building permits by work type (New, Addition and or Alteration,
--     Demolition), with the median.
WITH b AS (
    SELECT COALESCE(work_type, '(blank)') AS work_type, days_to_issue
    FROM permits
    WHERE permit_type = 'Building' AND days_to_issue IS NOT NULL
),
ordered AS (
    SELECT work_type, days_to_issue,
           ROW_NUMBER() OVER (PARTITION BY work_type ORDER BY days_to_issue) AS rn,
           COUNT(*)     OVER (PARTITION BY work_type)                       AS n
    FROM b
),
medians AS (
    SELECT work_type, AVG(days_to_issue) AS median_days
    FROM ordered
    WHERE rn IN ((n + 1) / 2, (n + 2) / 2)
    GROUP BY work_type
)
SELECT
    b.work_type,
    COUNT(*) AS issued_permits,
    m.median_days,
    ROUND(AVG(b.days_to_issue), 1) AS avg_days
FROM b
JOIN medians AS m ON m.work_type = b.work_type
GROUP BY b.work_type
ORDER BY m.median_days DESC;
