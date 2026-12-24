-- 01_clean.sql  | DuckDB. Input: read_csv of the raw files (path via ${RAW}).
-- Produces: orders_stage (all rows w/ normalised fields), orders_clean (1 row per real order), dq_log

CREATE OR REPLACE TABLE raw_orders AS SELECT * FROM read_csv('${RAW}/orders.csv', header=true, types={'created_at':'VARCHAR'});

CREATE OR REPLACE TABLE stage AS
SELECT *,
  -- fix 1: city spellings -> 4 canonical cities
  CASE lower(trim(city))
    WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
    WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai'
    WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
    WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad' END AS city_c,
  -- fix 2: legacy_pos timestamps end in 'Z' = UTC; app timestamps are IST. Normalise everything to IST.
  CASE WHEN created_at LIKE '%Z' THEN CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP) + INTERVAL 330 MINUTE
       ELSE CAST(created_at AS TIMESTAMP) END AS ts_ist,
  (created_at LIKE '%Z') AS was_utc,
  order_id LIKE '%-R' AS is_refund_row,
  CASE WHEN order_id LIKE '%-R' THEN replace(order_id,'-R','') ELSE order_id END AS parent_id
FROM raw_orders;

-- fix 3: drop test/QA orders (is_test flag = order_id 'T*' = customer C_TEST_QA, gmv=1)
-- fix 4: exact duplicate rows, then same-order double logging (app + legacy_pos, identical after UTC->IST)
CREATE OR REPLACE TABLE nontest AS SELECT * FROM stage WHERE NOT is_test;
CREATE OR REPLACE TABLE dedup AS
SELECT * EXCLUDE (rn) FROM (
  SELECT *, row_number() OVER (PARTITION BY order_id ORDER BY (source_system='app') DESC, created_at) rn FROM nontest) WHERE rn=1;

-- fix 5: refunds are separate negative rows ('<id>-R', +6h after the order). Attach to parent order; never count as an order.
CREATE OR REPLACE TABLE refunds AS
SELECT parent_id, sum(-gmv) AS refund_gmv FROM dedup WHERE is_refund_row GROUP BY 1;

CREATE OR REPLACE TABLE orders_clean AS
SELECT d.order_id, d.customer_id, d.store_id, d.rider_id, d.city_c AS city, d.ts_ist, CAST(d.ts_ist AS DATE) AS order_date,
  hour(d.ts_ist) AS hr,
  CASE WHEN hour(d.ts_ist)<4 THEN 'Night 00-04' WHEN hour(d.ts_ist)<6 THEN 'Early 04-06'
       WHEN hour(d.ts_ist)<22 THEN 'Day 06-22' ELSE 'Late 22-24' END AS hour_band,
  hour(d.ts_ist)<4 AS is_night,
  d.source_system, d.status, d.gmv, d.discount, d.delivery_fee, d.promo_code, d.promised_minutes, d.delivered_minutes,
  coalesce(r.refund_gmv,0) AS refund_gmv,
  s.night_enabled, e.experiment_group,
  CAST(d.ts_ist AS DATE) >= DATE '2026-09-28' AS post_launch,
  CAST(floor(date_diff('day', DATE '2026-09-28', CAST(d.ts_ist AS DATE))/7.0) AS INT) AS exp_week,   -- <0 = pre-launch
  CAST(date_trunc('week', d.ts_ist) AS DATE) AS cal_week
FROM dedup d
LEFT JOIN refunds r ON r.parent_id=d.order_id
JOIN read_csv_auto('${RAW}/stores.csv') s USING (store_id)
JOIN read_csv_auto('${RAW}/experiment_assignment.csv') e USING (customer_id)
WHERE NOT d.is_refund_row;

CREATE OR REPLACE TABLE stores_t AS SELECT * FROM read_csv_auto('${RAW}/stores.csv');
CREATE OR REPLACE TABLE assign AS SELECT * FROM read_csv_auto('${RAW}/experiment_assignment.csv');

-- data-quality log (counts before/after)
CREATE OR REPLACE TABLE dq_log AS
SELECT 'raw rows' AS issue, (SELECT count(*) FROM raw_orders) AS rows_affected, '' AS fix
UNION ALL SELECT 'city spelling variants (13 -> 4)', (SELECT count(*) FROM stage WHERE city<>city_c), 'trim+lower+map to 4 canonical cities'
UNION ALL SELECT 'legacy_pos timestamps in UTC (Z suffix)', (SELECT count(*) FROM stage WHERE was_utc), 'add 5h30m -> IST'

UNION ALL SELECT 'test / QA orders (is_test, T-ids, C_TEST_QA, gmv=1)', (SELECT count(*) FROM stage WHERE is_test), 'dropped'
UNION ALL SELECT 'exact duplicate rows', (SELECT count(*) FROM nontest)-(SELECT count(*) FROM (SELECT DISTINCT * FROM nontest)), 'surplus copies dropped'
UNION ALL SELECT 'same order logged twice (app + legacy_pos; equal only after UTC->IST)', (SELECT count(*) FROM nontest)-(SELECT count(*) FROM dedup)-(SELECT count(*) FROM nontest)+(SELECT count(*) FROM (SELECT DISTINCT * FROM nontest)), 'keep app record'
UNION ALL SELECT 'total duplicate order_id rows removed (exact + double-logged)', (SELECT count(*) FROM nontest)-(SELECT count(*) FROM dedup), 'keep 1 row per order_id, prefer app record'
UNION ALL SELECT 'refund rows (negative gmv, id ending -R)', (SELECT count(*) FROM dedup WHERE is_refund_row), 'attached to parent order as refund_gmv; not counted as orders; hour/group taken from parent'
UNION ALL SELECT 'refund rows whose own timestamp is in the night window but parent is not', (SELECT count(*) FROM dedup r JOIN dedup p ON p.order_id=r.parent_id WHERE r.is_refund_row AND hour(r.ts_ist)<4 AND hour(p.ts_ist)>=4), 'would be mis-attributed to night if refunds treated as orders'
UNION ALL SELECT 'clean order rows (all statuses)', (SELECT count(*) FROM orders_clean), ''
UNION ALL SELECT '  delivered', (SELECT count(*) FROM orders_clean WHERE status IN ('DELIVERED','REFUNDED')), 'refunded parents stay delivered'
UNION ALL SELECT '  cancelled', (SELECT count(*) FROM orders_clean WHERE status='CANCELLED'), 'no revenue, no delivery cost assumed';
