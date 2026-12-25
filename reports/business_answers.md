# Zippto Night Owl: Business Analysis Report

**Analysis period:** 28 September – 22 November 2026  
**Tools:** Python, Pandas, DuckDB SQL and Streamlit

## Data definitions

- Night: orders placed from 00:00 to 03:59 IST.
- Day: all other hours.
- Since launch: 28 September 2026 onwards.
- Delivered-order metrics exclude cancelled and refunded transactions.
- Net GMV subtracts refunded GMV from delivered GMV.
- All timestamps are analysed in IST.

## Q1. How many delivered orders are there after cleaning (all 16 weeks)?

**Answer: 316,981 delivered orders.**

SQL:
```sql
SELECT COUNT(*) AS total_delivered_orders
FROM delivered_orders;
```

## Q2. What is the net GMV by city since launch? Rank the cities.

**Answer:**

| Rank | City | Net GMV (₹) |
|---|---|---:|
| 1 | Bengaluru | 32,119,888.75 |
| 2 | Mumbai | 29,161,024.59 |
| 3 | Gurugram | 17,013,914.02 |
| 4 | Hyderabad | 16,812,980.89 |

SQL:
```sql
SELECT city, SUM(gmv) AS net_gmv
FROM orders
WHERE created_at_ist >=
    TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
    AND status IN ('DELIVERED', 'REFUNDED')
GROUP BY city
ORDER BY net_gmv DESC;
```

## Q3. What share of orders since launch are night orders?

**Answer: 16.89% of delivered orders.**

- Night delivered orders: 29,343
- Total delivered orders: 173,726

SQL:
```sql
SELECT
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE EXTRACT(HOUR FROM created_at_ist) < 4
        ) / COUNT(*), 2
    ) AS night_order_share_pct
FROM delivered_orders
WHERE created_at_ist >=
    TIMESTAMPTZ '2026-09-28 00:00:00+05:30';
```

## Q4. What is the average order value of night and day orders?

**Answer:**

| Hour band | Delivered orders | AOV (₹) |
|---|---:|---:|
| Day | 144,383 | 575.30 |
| Night | 29,343 | 475.08 |

SQL:
```sql
SELECT
    CASE WHEN EXTRACT(HOUR FROM created_at_ist) < 4
         THEN 'Night' ELSE 'Day' END AS hour_band,
    ROUND(SUM(gmv) / COUNT(*), 2) AS aov
FROM delivered_orders
WHERE created_at_ist >=
    TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
GROUP BY hour_band;
```

## Q5. What is the on-time percentage for night and day orders?

**Answer:**

| Hour band | On-time orders | Eligible orders | On-time % |
|---|---:|---:|---:|
| Day | 96,136 | 144,383 | 66.58% |
| Night | 23,566 | 29,343 | 80.31% |

SQL:
```sql
SELECT
    CASE WHEN EXTRACT(HOUR FROM created_at_ist) < 4
         THEN 'Night' ELSE 'Day' END AS hour_band,
    COUNT(*) FILTER (
        WHERE delivered_minutes <= promised_minutes
    ) AS on_time_orders,
    COUNT(*) AS eligible_orders,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE delivered_minutes <= promised_minutes
        ) / COUNT(*), 2
    ) AS on_time_pct
FROM delivered_orders
WHERE created_at_ist >=
    TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
GROUP BY hour_band;
```

## Q6. What is the contribution margin per order for night and day?

**Answer:**

| Hour band | Contribution per delivered order |
|---|---:|
| Day | ₹95.07 |
| Night | –₹25.40 |

Night contribution after fixed store costs is approximately **–₹745,278**.

Calculation methodology:

- Net revenue = 22% × (GMV − discount) + delivery fee.
- Variable costs include rider cost and ₹7 packaging cost per delivered order.
- Night store costs = ₹2,300 per enabled store per night.
- Fixed store costs include all 16 night-enabled stores and nights with zero orders.

The full calculation was performed in Python using the supplied cost files, including store-nights with no orders.

## Q7. Which city has the most negative contribution margin per night order?

**Answer: Hyderabad.**

| City | Night contribution per order |
|---|---:|
| Bengaluru | –₹5.81 |
| Mumbai | –₹13.16 |
| Gurugram | –₹54.37 |
| Hyderabad | –₹56.09 |

The full city-level contribution calculation includes variable costs and allocated fixed night-store costs.

## Q8. What is the night repeat rate?

**Answer: 85.72%.**

- Customers with at least one night order: 8,968.
- Customers with two or more night orders: 7,687.

SQL:
```sql
WITH customer_night_orders AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM delivered_orders
    WHERE created_at_ist >=
        TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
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
        ) / COUNT(*), 2
    ) AS night_repeat_rate_pct
FROM customer_night_orders;
```

## Q9. What is the refund rate for night and day orders?

**Answer:**

| Hour band | Refunded GMV (₹) | Delivered GMV (₹) | Refund rate |
|---|---:|---:|---:|
| Day | 1,378,884.67 | 83,063,651.18 | 1.66% |
| Night | 517,112.52 | 13,940,154.26 | 3.71% |

SQL:
```sql
SELECT
    CASE WHEN EXTRACT(HOUR FROM created_at_ist) < 4
         THEN 'Night' ELSE 'Day' END AS hour_band,
    ABS(SUM(gmv) FILTER (
        WHERE status = 'REFUNDED'
    )) AS refunded_gmv,
    SUM(gmv) FILTER (
        WHERE status = 'DELIVERED'
    ) AS delivered_gmv,
    ROUND(
        100.0 * ABS(SUM(gmv) FILTER (
            WHERE status = 'REFUNDED'
        )) /
        NULLIF(SUM(gmv) FILTER (
            WHERE status = 'DELIVERED'
        ), 0), 2
    ) AS refund_rate_pct
FROM orders
WHERE created_at_ist >=
    TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
    AND status IN ('DELIVERED', 'REFUNDED')
GROUP BY hour_band;
```

## Q10. How many duplicate order rows were removed?

**Answer: 3,702 repeated order-ID records were removed during deduplication.**

There were also 1,133 exact duplicate rows in the raw dataset. The cleaning process removed overlapping records between the app and legacy POS sources, retaining one record per order ID.

## Q11. How many raw rows have timestamps stamped in UTC?

**Answer: 102,224 raw rows.**

These records came from the `legacy_pos` source system and were converted from UTC to IST during cleaning.

SQL:
```sql
SELECT COUNT(*) AS raw_utc_source_rows
FROM read_csv_auto(
    'data/raw/1797833337810-zippto_night_owl_v1.1/orders.csv'
)
WHERE source_system = 'legacy_pos';
```

## Q12. How many night orders per assigned user did each experiment group place?

**Answer:**

|Free delivery group:
21,098 assigned users
15,438 night delivered orders
0.731728 night orders per assigned user
21.45% night conversion

Control group:
20,902 assigned users
13,324 night delivered orders
0.637451 night orders per assigned user
21.13% night conversion

Relative night-order frequency lift: 14.79%

Night conversion significance test:
p-value = 0.422684
Not statistically significant at the 5% level.

95% confidence interval for the difference in night orders per assigned user:
0.0649 to 0.1245.
```

The comparison uses delivered night orders and all assigned customers as the denominator, including assigned customers with zero delivered night orders.

The higher observed order frequency does not by itself prove that free delivery caused a statistically significant improvement. Further significance testing using the same delivered-only definition is required.

---

## Overall Business Findings

1. Day orders generate positive contribution, while night operations lose money after fixed store costs.
2. Night AOV is lower than day AOV.
3. Night delivery has a higher on-time percentage but also a higher refund rate.
4. Bengaluru is closest to night contribution break-even; Hyderabad has the weakest city-level contribution.
5. Free delivery is associated with higher night-order frequency, but its contribution per delivered order is lower than control before fixed store costs.

**Business recommendation:** Continue evaluating late-night operations selectively, avoid unrestricted free delivery and focus on improving night profitability before expanding the service.