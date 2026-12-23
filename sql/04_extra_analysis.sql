-- 04_extra_analysis.sql | supporting queries for the report (break-even, stores, promo, band mix). Same conventions as 03.
-- X1  Margin build-up per delivered order (post-launch)
SELECT hour_band, round(avg(gmv),1) gmv, round(avg(discount),1) discount, round(avg(goods_margin),1) goods_margin_22pct, round(avg(fee_rev),1) delivery_fee,
  round(avg(refund_loss),1) refund_loss, round(avg(net_revenue),1) net_revenue, round(avg(rider_cost),1) rider, round(avg(packaging_cost),1) packaging,
  round(avg(cm_variable),1) cm_before_store, round(avg(store_cost),1) night_store, round(avg(cm_full),1) cm_per_order FROM order_econ WHERE post_launch GROUP BY 1 ORDER BY 1;
-- X2  Contribution margin per order by city x band (post-launch)
SELECT city, hour_band, count(*) orders, round(avg(cm_variable),1) cm_before_store, round(avg(cm_full),1) cm_per_order, round(sum(cm_full)) total_cm FROM order_econ WHERE post_launch GROUP BY 1,2 ORDER BY 1,2;
-- X3  Break-even volume per store-night vs actual
SELECT round(count(*)*1.0/count(DISTINCT (store_id,order_date)),1) AS actual_orders_per_store_night, round(2300.0/avg(cm_variable),1) AS breakeven_orders_per_store_night,
  round(sum(cm_variable)) AS night_cm_before_store, count(DISTINCT (store_id,order_date))*2300 AS store_cost, round(sum(cm_full)) AS night_net_pnl FROM order_econ WHERE is_night;
-- X4  Worst/best night stores by net P&L
SELECT store_id, city, count(*) night_orders, round(avg(cm_full),1) cm_per_order, round(sum(cm_full)) net_pnl FROM order_econ WHERE is_night GROUP BY 1,2 ORDER BY net_pnl;
-- X5  Refund and cancellation rates, night vs day (post-launch, all statuses)
SELECT is_night, round(100.0*count(*) FILTER (status='CANCELLED')/count(*),2) cancel_pct, round(100.0*count(*) FILTER (refund_gmv>0)/count(*) FILTER (status='DELIVERED'),2) refund_pct,
  round(100.0*sum(refund_gmv)/sum(gmv) FILTER (status='DELIVERED'),2) refunded_gmv_pct FROM orders_clean WHERE post_launch GROUP BY 1;
-- X6  Night promo effect: NIGHT15 vs no-promo night orders (post-launch)
SELECT coalesce(promo_code,'none') promo, count(*) orders, round(avg(gmv),1) aov, round(avg(discount),1) discount, round(avg(cm_variable),1) cm_before_store, round(avg(cm_full),1) cm_per_order FROM order_econ WHERE post_launch AND is_night GROUP BY 1 ORDER BY 1;
-- X7  Orders and share by hour band (post-launch)
SELECT hour_band, count(*) AS orders, round(100.0*count(*)/sum(count(*)) OVER (),1) AS pct, round(sum(gmv-refund_gmv)) AS net_gmv FROM order_econ WHERE post_launch GROUP BY 1 ORDER BY 1;
