-- 02_unit_economics.sql | contribution margin per delivered order.
-- Cost sheet: net revenue = 22% * (GMV - discount) + delivery fee ; rider cost by order hour ; packaging Rs7 ;
-- night store cost Rs2300 per night-enabled store per night since launch (2026-09-28), spread over that store-night's orders.
-- Refund: reverses 22% of refunded GMV (goods margin lost; delivery fee kept; rider/packaging cost already spent).
-- Cancelled orders: no revenue and (assumption) no rider/packaging cost.
CREATE OR REPLACE TABLE rider_cost AS SELECT * FROM read_csv_auto('${RAW}/cost_rider_by_hour.csv');

CREATE OR REPLACE TABLE store_night AS
SELECT store_id, order_date, count(*) AS night_orders, 2300.0/count(*) AS store_cost_per_order
FROM orders_clean WHERE is_night AND night_enabled AND status='DELIVERED' GROUP BY 1,2;

CREATE OR REPLACE TABLE order_econ AS
SELECT o.*, 
  0.22*(o.gmv-o.discount)                       AS goods_margin,
  o.delivery_fee                                AS fee_rev,
  -0.22*o.refund_gmv                            AS refund_loss,
  0.22*(o.gmv-o.discount)+o.delivery_fee-0.22*o.refund_gmv AS net_revenue,
  rc.rider_cost_per_order                       AS rider_cost,
  7.0                                           AS packaging_cost,
  coalesce(sn.store_cost_per_order,0)           AS store_cost,
  0.22*(o.gmv-o.discount)+o.delivery_fee-0.22*o.refund_gmv - rc.rider_cost_per_order - 7.0 AS cm_variable,
  0.22*(o.gmv-o.discount)+o.delivery_fee-0.22*o.refund_gmv - rc.rider_cost_per_order - 7.0 - coalesce(sn.store_cost_per_order,0) AS cm_full,
  (o.delivered_minutes <= o.promised_minutes) AS on_time
FROM orders_clean o
JOIN rider_cost rc ON rc.hour=o.hr
LEFT JOIN store_night sn ON sn.store_id=o.store_id AND sn.order_date=o.order_date AND o.is_night
WHERE o.status='DELIVERED';
