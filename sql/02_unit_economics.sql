-- 02_unit_economics.sql | contribution margin per delivered order.
-- Cost sheet: net revenue = 22% * (GMV - discount) + delivery fee ; rider cost by order hour ; packaging Rs7 ;
-- night store cost Rs2300 per night-enabled store per night since launch (2026-09-28), spread over that store-night's orders.
-- Refund: reverses 22% of refunded GMV (goods margin lost; delivery fee kept; rider/packaging cost already spent).
-- Cancelled orders: no revenue and (assumption) no rider/packaging cost.
CREATE OR REPLACE TABLE rider_cost AS SELECT * FROM read_csv_auto('${RAW}/cost_rider_by_hour.csv');

-- Store-nights come from the CALENDAR (night-enabled stores x every date from launch to the last order date), not from orders,
-- so a store-night with zero orders still carries its Rs2300. A store-night with orders spreads its cost over its delivered orders;
-- an empty store-night's cost is pooled over that city's night orders. Total allocated cost = 2300 x store-nights (asserted in run_econ.py).
CREATE OR REPLACE TABLE store_nights AS
SELECT s.store_id, s.city, CAST(g.d AS DATE) AS order_date
FROM stores_t s CROSS JOIN generate_series(DATE '2026-09-28', (SELECT max(order_date) FROM orders_clean), INTERVAL 1 DAY) AS g(d)
WHERE s.night_enabled;

CREATE OR REPLACE TABLE store_night AS
SELECT n.store_id, n.city, n.order_date, coalesce(c.k,0) AS night_orders,
  CASE WHEN coalesce(c.k,0)>0 THEN 2300.0/c.k ELSE 0 END AS store_cost_per_order,
  CASE WHEN coalesce(c.k,0)=0 THEN 2300.0 ELSE 0 END AS empty_store_night_cost
FROM store_nights n
LEFT JOIN (SELECT store_id, order_date, count(*) AS k FROM orders_clean WHERE is_night AND night_enabled AND status='DELIVERED' GROUP BY 1,2) c
  USING (store_id, order_date);

CREATE OR REPLACE TABLE city_pool AS
SELECT e.city, e.cost / o.n AS pool_per_order FROM
 (SELECT city, sum(empty_store_night_cost) AS cost FROM store_night GROUP BY 1) e
 JOIN (SELECT city, count(*) AS n FROM orders_clean WHERE is_night AND status='DELIVERED' AND post_launch GROUP BY 1) o USING (city);

CREATE OR REPLACE TABLE order_econ AS
SELECT o.*, 
  0.22*(o.gmv-o.discount)                       AS goods_margin,
  o.delivery_fee                                AS fee_rev,
  -0.22*o.refund_gmv                            AS refund_loss,
  0.22*(o.gmv-o.discount)+o.delivery_fee-0.22*o.refund_gmv AS net_revenue,
  rc.rider_cost_per_order                       AS rider_cost,
  7.0                                           AS packaging_cost,
  coalesce(sn.store_cost_per_order,0)+coalesce(cp.pool_per_order,0) AS store_cost,
  0.22*(o.gmv-o.discount)+o.delivery_fee-0.22*o.refund_gmv - rc.rider_cost_per_order - 7.0 AS cm_variable,
  0.22*(o.gmv-o.discount)+o.delivery_fee-0.22*o.refund_gmv - rc.rider_cost_per_order - 7.0 - (coalesce(sn.store_cost_per_order,0)+coalesce(cp.pool_per_order,0)) AS cm_full,
  (o.delivered_minutes <= o.promised_minutes) AS on_time
FROM orders_clean o
JOIN rider_cost rc ON rc.hour=o.hr
LEFT JOIN store_night sn ON sn.store_id=o.store_id AND sn.order_date=o.order_date AND o.is_night
LEFT JOIN city_pool cp ON cp.city=o.city AND o.is_night AND o.post_launch
WHERE o.status='DELIVERED';
