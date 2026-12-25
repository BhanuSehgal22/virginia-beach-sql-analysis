-- =====================================================================
-- 03_application_volume.sql
-- Question: how many permit applications does Virginia Beach receive,
-- and is the number changing?
-- =====================================================================

-- Q1. Permits per application year. 2026 stops on December 18, so it is
--     not a full year.
SELECT application_year, COUNT(*) AS permits
FROM permits
GROUP BY application_year
ORDER BY application_year;

-- Q2. Like-for-like comparison: January 1 to December 18 of each year,
--     with the change from the year before (LAG window function).
WITH same_period AS (
    SELECT application_year, COUNT(*) AS permits
    FROM permits
    WHERE STRFTIME('%m-%d', application_date) <= '12-18'
    GROUP BY application_year
)
SELECT
    application_year,
    permits,
    LAG(permits) OVER (ORDER BY application_year)                       AS prior_year_permits,
    permits - LAG(permits) OVER (ORDER BY application_year)             AS change,
    ROUND(100.0 * (permits * 1.0 / LAG(permits) OVER (ORDER BY application_year) - 1), 1)
                                                                        AS pct_change
FROM same_period
ORDER BY application_year;

-- Q3. Change from 2023 to 2026 over the same January 1 - December 18 period.
WITH same_period AS (
    SELECT application_year, COUNT(*) AS permits
    FROM permits
    WHERE STRFTIME('%m-%d', application_date) <= '12-18'
    GROUP BY application_year
)
SELECT
    MAX(CASE WHEN application_year = 2023 THEN permits END) AS permits_2023,
    MAX(CASE WHEN application_year = 2026 THEN permits END) AS permits_2026,
    MAX(CASE WHEN application_year = 2026 THEN permits END)
      - MAX(CASE WHEN application_year = 2023 THEN permits END) AS change,
    ROUND(100.0 * (MAX(CASE WHEN application_year = 2026 THEN permits END) * 1.0
                 / MAX(CASE WHEN application_year = 2023 THEN permits END) - 1), 1) AS pct_change
FROM same_period;

-- Q4. Permit mix: count and share of all permits by permit type,
--     with rank (RANK window function).
SELECT
    RANK() OVER (ORDER BY COUNT(*) DESC) AS rank,
    permit_type,
    COUNT(*) AS permits,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM permits), 1) AS pct_of_permits
FROM permits
GROUP BY permit_type
ORDER BY permits DESC;

-- Q5. Which permit types grew or shrank between 2023 and 2025?
--     Two full years, joined to each other by permit type (a self-join of
--     the yearly totals).
WITH yearly AS (
    SELECT permit_type, application_year, COUNT(*) AS permits
    FROM permits
    WHERE application_year IN (2023, 2025)
    GROUP BY permit_type, application_year
)
SELECT
    a.permit_type,
    a.permits AS permits_2023,
    b.permits AS permits_2025,
    b.permits - a.permits AS change,
    ROUND(100.0 * (b.permits * 1.0 / a.permits - 1), 1) AS pct_change
FROM yearly AS a
JOIN yearly AS b
  ON b.permit_type = a.permit_type
WHERE a.application_year = 2023
  AND b.application_year = 2025
ORDER BY change DESC;

-- Q6. Seasonality: average applications per calendar month across the
--     three full years, 2023-2025.
SELECT
    STRFTIME('%m', application_date) AS month,
    COUNT(*) AS permits_3_years,
    ROUND(COUNT(*) / 3.0, 0) AS avg_permits_per_month
FROM permits
WHERE application_year BETWEEN 2023 AND 2025
GROUP BY month
ORDER BY month;

-- Q7. Monthly series, used for the trend chart.
SELECT application_month, COUNT(*) AS permits
FROM permits
GROUP BY application_month
ORDER BY application_month;
