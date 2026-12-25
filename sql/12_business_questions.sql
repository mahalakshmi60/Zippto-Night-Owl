
-- ============================================================
-- ZIPPTO NIGHT OWL
-- SQL ANALYSIS: 12 BUSINESS QUESTIONS
-- Database: DuckDB
-- ============================================================

-- Load cleaned datasets as DuckDB views.
-- Run these statements from the project root directory.

CREATE OR REPLACE VIEW orders AS
SELECT *
FROM read_csv_auto('data/processed/cleaned_orders.csv');

CREATE OR REPLACE VIEW delivered_orders AS
SELECT *
FROM read_csv_auto('data/processed/cleaned_delivered_orders.csv');

-- Q1. How many delivered orders are there after cleaning?

SELECT COUNT(*) AS total_delivered_orders
FROM delivered_orders;


-- Q2. What is the net GMV by city since launch?
-- Net GMV = delivered GMV minus refunded GMV.
SELECT
    city,
    SUM(gmv) AS net_gmv
FROM orders
WHERE created_at_ist >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
  AND status IN ('DELIVERED', 'REFUNDED')
GROUP BY city
ORDER BY net_gmv DESC;


-- Q3. What percentage of orders are placed at night?
-- Night = 00:00 to 03:59 IST.

SELECT
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE EXTRACT(HOUR FROM created_at_ist) < 4
        ) / COUNT(*),
        2
    ) AS night_order_share_pct
FROM delivered_orders
WHERE created_at_ist >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30';


-- Q4. What is the average order value (AOV) during night vs day?

SELECT
    CASE
        WHEN EXTRACT(HOUR FROM created_at_ist) < 4
        THEN 'Night'
        ELSE 'Day'
    END AS hour_band,
    COUNT(*) AS delivered_orders,
    SUM(gmv) AS total_gmv,
    ROUND(SUM(gmv) / COUNT(*), 2) AS aov
FROM delivered_orders
WHERE created_at_ist >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
GROUP BY hour_band
ORDER BY hour_band;


-- Q5. What percentage of orders are delivered on time?

SELECT
    CASE
        WHEN EXTRACT(HOUR FROM created_at_ist) < 4
        THEN 'Night'
        ELSE 'Day'
    END AS hour_band,
    COUNT(*) AS eligible_orders,
    COUNT(*) FILTER (
        WHERE delivered_minutes <= promised_minutes
    ) AS on_time_orders,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE delivered_minutes <= promised_minutes
        ) / COUNT(*),
        2
    ) AS on_time_pct
FROM delivered_orders
WHERE created_at_ist >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
GROUP BY hour_band
ORDER BY hour_band;


-- Q6. What is contribution margin per delivered order
-- during night vs day?
-- Full cost calculation will be included in the Python analysis.
-- This query gives the order counts and GMV for validation.

SELECT
    CASE
        WHEN EXTRACT(HOUR FROM created_at_ist) < 4
        THEN 'Night'
        ELSE 'Day'
    END AS hour_band,
    COUNT(*) AS delivered_orders,
    SUM(gmv) AS delivered_gmv,
    SUM(discount) AS total_discounts,
    SUM(delivery_fee) AS delivery_fees
FROM delivered_orders
WHERE created_at_ist >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
GROUP BY hour_band
ORDER BY hour_band;


-- Q7. Which city has the lowest night contribution margin per order?
-- This query provides night-order totals by city.
-- Full contribution margin, including fixed store costs,
-- is calculated in the Python analysis.

SELECT
    city,
    COUNT(*) AS night_delivered_orders,
    SUM(gmv) AS night_delivered_gmv
FROM delivered_orders
WHERE created_at_ist >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
  AND EXTRACT(HOUR FROM created_at_ist) < 4
GROUP BY city
ORDER BY city;


-- Q8. What percentage of night customers placed
-- two or more night orders?

WITH customer_night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM delivered_orders
    WHERE created_at_ist >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
      AND EXTRACT(HOUR FROM created_at_ist) < 4
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS customers_with_night_orders,
    COUNT(*) FILTER (
        WHERE night_orders >= 2
    ) AS repeat_night_customers,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE night_orders >= 2
        ) / COUNT(*),
        2
    ) AS night_repeat_rate_pct
FROM customer_night_orders;


-- Q9. What is the refund rate by night vs day?
-- Refund rate = refunded GMV / delivered GMV.

SELECT
    CASE
        WHEN EXTRACT(HOUR FROM created_at_ist) < 4
        THEN 'Night'
        ELSE 'Day'
    END AS hour_band,

    ABS(SUM(gmv) FILTER (
        WHERE status = 'REFUNDED'
    )) AS refunded_gmv,

    SUM(gmv) FILTER (
        WHERE status = 'DELIVERED'
    ) AS delivered_gmv,

    ROUND(
        100.0 * ABS(SUM(gmv) FILTER (
            WHERE status = 'REFUNDED'
        ))
        / NULLIF(
            SUM(gmv) FILTER (
                WHERE status = 'DELIVERED'
            ), 0
        ),
        2
    ) AS refund_rate_pct

FROM orders
WHERE created_at_ist >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
  AND status IN ('DELIVERED', 'REFUNDED')
GROUP BY hour_band
ORDER BY hour_band;


-- Q10. How many duplicate order records were removed?

WITH raw_orders AS (
    SELECT *
    FROM read_csv_auto(
        'data/raw/1797833337810-zippto_night_owl_v1.1/orders.csv'
    )
),
ranked_orders AS (
    SELECT
        order_id,
        ROW_NUMBER() OVER (
            PARTITION BY order_id
            ORDER BY order_id
        ) AS row_number
    FROM raw_orders
)
SELECT
    COUNT(*) AS duplicate_order_records
FROM ranked_orders
WHERE row_number > 1;


-- Q11. How many raw records came from the UTC source?

SELECT
    COUNT(*) AS raw_utc_source_rows
FROM read_csv_auto(
    'data/raw/1797833337810-zippto_night_owl_v1.1/orders.csv'
)
WHERE source_system = 'legacy_pos';


-- Q12. How many night orders did each experiment group
-- generate per assigned user?

CREATE OR REPLACE VIEW experiment_assignment AS
SELECT *
FROM read_csv_auto(
    'data/raw/1797833337810-zippto_night_owl_v1.1/experiment_assignment.csv'
);

SELECT
    e.experiment_group,
    COUNT(DISTINCT e.customer_id) AS assigned_users,

    COUNT(DISTINCT o.order_id) FILTER (
    WHERE o.status = 'DELIVERED'
          AND EXTRACT(HOUR FROM o.created_at_ist) < 4
    ) AS night_orders,

    ROUND(
        COUNT(DISTINCT o.order_id) FILTER (
            WHERE o.status = 'DELIVERED'
              AND EXTRACT(HOUR FROM o.created_at_ist) < 4
        ) * 1.0
        / COUNT(DISTINCT e.customer_id),
        4
    ) AS night_orders_per_user

FROM experiment_assignment e
LEFT JOIN orders o
    ON e.customer_id = o.customer_id
AND o.created_at_ist >= timezone(
    'Asia/Kolkata',
    CAST(e.assigned_at AS TIMESTAMP)
    + INTERVAL '5 hours 30 minutes'
)
   AND o.created_at_ist >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'

GROUP BY e.experiment_group
ORDER BY e.experiment_group;


-- DIAGNOSTIC 1: Check GMV by status and city

SELECT
    city,
    status,
    COUNT(*) AS order_count,
    SUM(gmv) AS total_gmv
FROM orders
WHERE created_at_ist >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
GROUP BY city, status
ORDER BY city, status;


-- DIAGNOSTIC 2: Check experiment assignment timestamp

-- Check experiment assignment timestamp type
SELECT
    typeof(assigned_at) AS assignment_timestamp_type
FROM experiment_assignment
LIMIT 1;


-- Check experiment assignment date range
SELECT
    MIN(assigned_at) AS earliest_assignment,
    MAX(assigned_at) AS latest_assignment
FROM experiment_assignment;

