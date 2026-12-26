-- 03_questions.sql | the 12 official business questions. Conventions from the brief:
-- night = order placed 00:00-04:00 IST, day = everything else; since launch = on/after 2026-09-28 00:00 IST; cleaned, delivered orders only.
-- Refunds follow their parent order (hour/date/group of the parent). Marker "-- Qn" is parsed by src/run_questions.py.

-- Q1  Delivered orders after cleaning (all 16 weeks)
SELECT count(*) AS delivered_orders
FROM order_econ;

-- Q2  Net GMV (GMV minus refunds) by city since launch, ranked
SELECT rank() OVER (ORDER BY sum(gmv-refund_gmv) DESC) AS rnk,
    city,
    round(sum(gmv-refund_gmv)) AS net_gmv,
    round(sum(gmv)) AS gmv,
    round(sum(refund_gmv)) AS refunded_gmv
FROM order_econ
WHERE post_launch
GROUP BY city
ORDER BY rnk;

-- Q3  Share of orders since launch that are night orders (%)
SELECT round(100.0*count(*) FILTER (is_night)/count(*),2) AS night_share_pct,
    count(*) FILTER (is_night) AS night_orders,
    count(*) AS all_orders
FROM order_econ
WHERE post_launch;

-- Q4  Average order value (GMV) night vs day since launch
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS band,
    count(*) AS orders,
    round(avg(gmv),2) AS aov
FROM order_econ
WHERE post_launch
GROUP BY 1
ORDER BY 1 DESC;

-- Q5  On-time % (delivered_minutes <= promised_minutes) night vs day since launch
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS band,
    round(100.0*avg(on_time::int),2) AS on_time_pct
FROM order_econ
WHERE post_launch
GROUP BY 1
ORDER BY 1 DESC;

-- Q6  Contribution margin per order night vs day since launch (net revenue after discounts - rider - packaging - night store cost).
--     Night store cost = every night-enabled store x every night since launch x Rs2300, INCLUDING store-nights with no orders (computed from the calendar, not from orders).
WITH nights AS (
    SELECT count(DISTINCT order_date) AS n
    FROM orders_clean
    WHERE post_launch
),
ns AS (
    SELECT count(*) AS stores
    FROM read_csv_auto('${RAW}/stores.csv')
    WHERE night_enabled
),
fixed AS (
    SELECT n*stores*2300.0 AS store_cost,
        n*stores AS store_nights
    FROM nights, ns
)
SELECT 'night' AS band,
    count(*) AS orders,
    round(sum(cm_variable)) AS margin_before_store,
    (SELECT store_cost FROM fixed) AS night_store_cost,
    round((sum(cm_variable)-(SELECT store_cost FROM fixed))/count(*),2) AS cm_per_order
FROM order_econ
WHERE post_launch AND is_night
UNION ALL SELECT 'day',
    count(*),
    round(sum(cm_variable)),
    0,
    round(avg(cm_variable),2)
FROM order_econ
WHERE post_launch AND NOT is_night;

-- Q7  City with the most negative contribution margin per night order (since launch)
WITH n AS (
    SELECT count(DISTINCT order_date) AS nights
    FROM orders_clean
    WHERE post_launch
),
city_cost AS (
    SELECT city,
        count(*) * (SELECT nights FROM n) * 2300.0 AS fixed_cost
    FROM read_csv_auto('${RAW}/stores.csv')
    WHERE night_enabled
    GROUP BY city
),
city_orders AS (
    SELECT city,
        count(*) AS night_orders,
        sum(cm_variable) AS variable_cm
    FROM order_econ
    WHERE post_launch AND is_night
    GROUP BY city
)
SELECT c.city,
    coalesce(o.night_orders,0) AS night_orders,
    round(coalesce(o.variable_cm,0)) AS margin_before_store,
    round(c.fixed_cost) AS store_cost,
    round((coalesce(o.variable_cm,0)-c.fixed_cost)/nullif(o.night_orders,0),2) AS cm_per_night_order
FROM city_cost c
LEFT JOIN city_orders o USING(city)
ORDER BY cm_per_night_order NULLS FIRST;

-- Q8  Night repeat rate: of customers with a night order since launch, % with 2 or more
WITH c AS (
    SELECT customer_id,
        count(*) AS n
    FROM order_econ
    WHERE post_launch AND is_night
    GROUP BY 1
)
SELECT count(*) AS night_customers,
    count(*) FILTER (n>=2) AS repeat_customers,
    round(100.0*count(*) FILTER (n>=2)/count(*),2) AS night_repeat_pct
FROM c;

-- Q9  Refund rate (refunded GMV as % of GMV) night vs day since launch
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS band,
    round(sum(refund_gmv)) AS refunded_gmv,
    round(sum(gmv)) AS gmv,
    round(100.0*sum(refund_gmv)/sum(gmv),2) AS refund_rate_pct
FROM order_econ
WHERE post_launch
GROUP BY 1
ORDER BY 1 DESC;

-- Q10 Duplicate order rows removed (test orders excluded; exact copies + same order logged by app and legacy POS)
SELECT (SELECT count(*) FROM nontest)
    - (SELECT count(*) FROM dedup) AS duplicate_rows_removed,
    (SELECT count(*) FROM nontest)
    - (SELECT count(*)
       FROM (SELECT DISTINCT * FROM nontest)) AS exact_duplicates;

-- Q11 Raw rows with timestamps in UTC (legacy POS, 'Z' suffix)
SELECT count(*) AS raw_rows_utc,
    count(*) FILTER (NOT is_test) AS excluding_test
FROM stage
WHERE was_utc;

-- Q12 Experiment: night orders per assigned user since launch, free delivery vs control, and % lift
WITH n AS (
    SELECT experiment_group g,
        count(*) AS night_orders
    FROM order_econ
    WHERE post_launch AND is_night
    GROUP BY 1
),
a AS (
    SELECT experiment_group g,
        count(*) AS users
    FROM assign
    GROUP BY 1
)
SELECT a.g AS experiment_group,
    a.users,
    n.night_orders,
    round(n.night_orders*1.0/a.users,4) AS night_orders_per_user,
    round(100.0*(
        (SELECT night_orders*1.0/users FROM n JOIN a USING (g) WHERE g='free_delivery')
        / (SELECT night_orders*1.0/users FROM n JOIN a USING (g) WHERE g='control')
        - 1), 2) AS lift_pct_free_vs_control
FROM a JOIN n USING (g)
ORDER BY 1;
