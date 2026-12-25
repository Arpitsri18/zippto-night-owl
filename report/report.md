---
title: "Zippto Night Owl: are late-night orders making or losing money?"
---
**Answer.** Night orders earn a positive margin per order (+₹46) but lose **₹24 per order (₹7.15 lakh over 56 nights)** once the ₹2,300 per store per night cost is included. The free-delivery experiment shows a real but **fading** volume lift (+37% in week 0, ~0% in week 7) at a cost of ₹25 per order, and it lowers total margin per customer. The CFO is right on cash. Growth's habit claim is not supported by 8 weeks of data. All numbers come from the cleaned data (SQL in `sql/`); the live dashboard is at <https://zippto-nightowl-2026.streamlit.app/> and the code is at <https://github.com/Arpitsri18/zippto-night-owl>.

**Recommendation.** End free night delivery. Keep nights in Bengaluru, run Mumbai on a 4-week probation, and pause Gurugram and Hyderabad nights (details in section 5).

**Scope note.** The dataset has no items table. Section 3 answers the brief's 12 questions. All numbers come from dataset v1. The v1.1 release was also run through the same pipeline: its six CSV files are byte-identical to v1 (SHA-256 match), so every result is the same.

# 1. Data quality (M1)

| # | Issue | Rows affected | Fix | Before → after |
|---|---|---|---|---|
| 1 | Legacy POS timestamps are UTC (`...Z`); app timestamps are IST | 102,224 legacy rows (101,970 non-test); 17,668 flip between night and not-night after the shift | +5h30m to IST. Evidence: after the shift both systems peak 19:00–20:00 | Night share shifts; midnight window now correct |
| 2 | City spelled 13 ways (Bengaluru, bengaluru , Bangalore, BLR, Bombay, mumbai, Gurgaon, gurugram, Hyd …) | 102,359 rows | trim, lower-case, map | 13 → 4 cities; all agree with store city and customer city |
| 3 | Test / QA orders (`T…` ids, customer `C_TEST_QA`, GMV ₹1) | 917 | dropped | 340,249 → 339,332 |
| 4 | Exact duplicate rows | 1,127 surplus copies | collapsed | 339,332 → 338,205 |
| 5 | Same order logged twice (app + legacy POS), identical only after UTC → IST | 2,558 | kept the app record | 338,205 → 335,647 rows (3,685 duplicates removed in total) |
| 6 | Refunds are separate negative-GMV rows (`<id>-R`), stamped exactly 6h after the order; 10,005 after de-duplication (123 were duplicated) | 10,005 | attached to the parent order as `refund_gmv`; never counted as orders; hour and group come from the parent | 335,647 → **325,642 orders** (316,981 delivered, 8,661 cancelled) |
| 7 | Consequence of 6: refund timestamps of daytime orders fall in 00:00–04:00 | 2,946 | see 6 | Without this, pre-launch night orders and night orders at non-night stores appear (1,473 and 1,267 raw rows respectively); with it, both are zero |

Checks that found nothing: all customers, stores and riders join; order city equals store city equals customer city; no orders before signup; no negative durations; `delivered_minutes` is null only for non-delivered rows.

# 2. Unit economics (M2)

Per delivered order (post-launch): net revenue = 22% × (GMV − discount) + delivery fee − 22% × refunded GMV. Costs: rider by order hour (₹58 for 00–04, ₹34 by day, ₹42 for 22–24), ₹7 packaging, and ₹2,300 per night-enabled store per night, spread over that store-night's delivered orders (all 896 store-nights have orders).

| Band | Orders | AOV | Net revenue | Rider | Packaging | Margin before store | Store cost | **Margin / order** |
|---|---|---|---|---|---|---|---|---|
| Day 06–22 | 129,727 | 575 | 136.7 | 34 | 7 | 95.7 | 0 | **+95.7** |
| Late 22–24 | 14,656 | 575 | 136.7 | 42 | 7 | 87.7 | 0 | **+87.7** |
| Night 00–04 | 29,343 | 475 | 110.9 | 58 | 7 | 45.9 | 70.2 | **−24.4** |

![](fig_margin.png)

Margin by city and hour band (post-launch, ₹ per delivered order; `outputs/X2.csv`):

| City | Hour band | Orders | Margin before store | Store cost | Margin / order |
|---|---|---|---|---|---|
| Bengaluru | Day 06–22 | 43,722 | 95.6 | 0.0 | **+95.6** |
| Bengaluru | Late 22–24 | 4,957 | 86.5 | 0.0 | **+86.5** |
| Bengaluru | Night 00–04 | 10,070 | 46.5 | 51.2 | **−4.7** |
| Gurugram | Day 06–22 | 23,159 | 96.1 | 0.0 | **+96.1** |
| Gurugram | Late 22–24 | 2,611 | 88.2 | 0.0 | **+88.2** |
| Gurugram | Night 00–04 | 5,239 | 44.9 | 98.4 | **−53.5** |
| Hyderabad | Day 06–22 | 23,025 | 95.5 | 0.0 | **+95.5** |
| Hyderabad | Late 22–24 | 2,556 | 89.2 | 0.0 | **+89.2** |
| Hyderabad | Night 00–04 | 5,061 | 47.1 | 101.8 | **−54.7** |
| Mumbai | Day 06–22 | 39,821 | 95.6 | 0.0 | **+95.6** |
| Mumbai | Late 22–24 | 4,532 | 87.8 | 0.0 | **+87.8** |
| Mumbai | Night 00–04 | 8,973 | 45.1 | 57.4 | **−12.3** |

By city (night, per order, fully loaded): Bengaluru −₹4.7, Mumbai −₹12.3, Gurugram −₹53.5, Hyderabad −₹54.7. The gap is volume: ~45 and ~40 orders per store-night in Bengaluru and Mumbai against ~23 in Gurugram and Hyderabad, with break-even at 50. **Night orders are margin-positive before fixed store cost and margin-negative after it.** Night total: ₹13.5 lakh before store cost, −₹20.6 lakh store cost, **−₹7.15 lakh**.

Assumptions (all flagged): cancelled orders cost nothing (if rider + packaging were incurred: −₹0.8 lakh more); refunds keep the delivery fee and the rider cost already spent; night AOV is ₹100 lower than day AOV and 18% of night orders use the NIGHT15 promo (average discount ₹60).

# 3. The 12 questions (M3)

Conventions from the brief: night = placed 00:00–04:00 IST, day = everything else, since launch = on/after 28 Sep 2026 00:00 IST, cleaned delivered orders. **Results below are from dataset v1. Dataset v1.1 was run through the same pipeline; its six CSV files are byte-identical to v1 (SHA-256 match), so all results are unchanged.** SQL runs in DuckDB over the tables built by `sql/01_clean.sql` and `sql/02_unit_economics.sql`; the same queries are in `sql/03_questions.sql` and the results in `outputs/Q*.csv`.

<table class="qa"><tr><th style="width:24%">Exact question</th><th style="width:40%">SQL query</th><th style="width:36%">Answer (units) and assumptions</th></tr><tr><td><b>Q1</b><br>How many delivered orders are there after cleaning (all 16 weeks)?</td><td><pre>SELECT count(*) AS delivered_orders FROM order_econ;</pre></td><td><b>316,981</b> delivered orders (count)<br><i>Assumptions:</i> Delivered = status DELIVERED after removing test orders and duplicates; refund rows are not orders; cancelled orders excluded.</td></tr><tr><td><b>Q2</b><br>Net GMV (GMV minus refunds) by city since launch, ranked.</td><td><pre>SELECT rank() OVER (ORDER BY sum(gmv-refund_gmv) DESC) AS rnk, city, round(sum(gmv-refund_gmv)) AS net_gmv, round(sum(gmv)) AS gmv, round(sum(refund_gmv)) AS refunded_gmv FROM order_econ WHERE post_launch GROUP BY city ORDER BY rnk;</pre></td><td><b>1. Bengaluru ₹32,123,772; 2. Mumbai ₹29,164,027; 3. Gurugram ₹17,017,373; 4. Hyderabad ₹16,815,853</b> (INR; net GMV = GMV − refunded GMV)<br><i>Assumptions:</i> Delivered orders on/after 28 Sep 2026 IST. A refund counts against its parent order's date.</td></tr><tr><td><b>Q3</b><br>Share of orders since launch that are night orders (%).</td><td><pre>SELECT round(100.0*count(*) FILTER (is_night)/count(*),2) AS night_share_pct, count(*) FILTER (is_night) AS night_orders, count(*) AS all_orders FROM order_econ WHERE post_launch;</pre></td><td><b>16.89%</b> (29,343 of 173,726 orders)<br><i>Assumptions:</i> Share of delivered orders since launch placed 00:00–04:00 IST.</td></tr><tr><td><b>Q4</b><br>Average order value (GMV) of night and of day orders since launch.</td><td><pre>SELECT CASE WHEN is_night THEN &#x27;night&#x27; ELSE &#x27;day&#x27; END AS band, count(*) AS orders, round(avg(gmv),2) AS aov FROM order_econ WHERE post_launch GROUP BY 1 ORDER BY 1 DESC;</pre></td><td>Night <b>₹475.08</b>, day <b>₹575.30</b> (INR per order)<br><i>Assumptions:</i> AOV = GMV per delivered order, before discounts and refunds. Day = every non-night order, including 22:00–24:00.</td></tr><tr><td><b>Q5</b><br>On-time % (delivered within the promised minutes) for night and day orders since launch.</td><td><pre>SELECT CASE WHEN is_night THEN &#x27;night&#x27; ELSE &#x27;day&#x27; END AS band, round(100.0*avg(on_time::int),2) AS on_time_pct FROM order_econ WHERE post_launch GROUP BY 1 ORDER BY 1 DESC;</pre></td><td>Night <b>80.31%</b>, day <b>66.58%</b> (% of delivered orders)<br><i>Assumptions:</i> On time = delivered_minutes ≤ promised_minutes. The promise is 15 min at night and 10 min by day, so the two are not like-for-like.</td></tr><tr><td><b>Q6</b><br>Contribution margin per order for night and day orders since launch (net revenue after discounts, minus rider, packaging and night store cost, including store-nights with no orders).</td><td><pre>--     Night store cost = every night-enabled store x every night since launch x Rs2300, INCLUDING store-nights with no orders (computed from the calendar, not from orders).
WITH nights AS (SELECT count(DISTINCT order_date) AS n FROM orders_clean WHERE post_launch),
     ns AS (SELECT count(*) AS stores FROM read_csv_auto(&#x27;raw/stores.csv&#x27;) WHERE night_enabled),
     fixed AS (SELECT n*stores*2300.0 AS store_cost, n*stores AS store_nights FROM nights, ns)
SELECT &#x27;night&#x27; AS band, count(*) AS orders, round(sum(cm_variable)) AS margin_before_store, (SELECT store_cost FROM fixed) AS night_store_cost,
       round((sum(cm_variable)-(SELECT store_cost FROM fixed))/count(*),2) AS cm_per_order FROM order_econ WHERE post_launch AND is_night
UNION ALL SELECT &#x27;day&#x27;, count(*), round(sum(cm_variable)), 0, round(avg(cm_variable),2) FROM order_econ WHERE post_launch AND NOT is_night;</pre></td><td>Night <b>₹-24.36</b>, day <b>₹94.88</b> (INR per delivered order)<br><i>Assumptions:</i> Net revenue = 22% × (GMV − discount) + delivery fee − 22% × refunded GMV; minus rider cost by order hour and ₹7 packaging. Night also bears ₹2,300 × night-enabled stores × nights since launch (16 × 56 = ₹20,60,800), counted from the calendar so zero-order store-nights are included (there are none in this dataset). Cancelled orders carry no cost (assumption).</td></tr><tr><td><b>Q7</b><br>Which city has the most negative contribution margin per night order?</td><td><pre>WITH n AS (SELECT count(DISTINCT order_date) AS nights FROM orders_clean WHERE post_launch),&#10;city_cost AS (SELECT city, count(*) * (SELECT nights FROM n) * 2300.0 AS fixed_cost FROM read_csv_auto(&#x27;${RAW}/stores.csv&#x27;) WHERE night_enabled GROUP BY city),&#10;city_orders AS (SELECT city, count(*) AS night_orders, sum(cm_variable) AS variable_cm FROM order_econ WHERE post_launch AND is_night GROUP BY city)&#10;SELECT c.city, coalesce(o.night_orders,0) AS night_orders, round(coalesce(o.variable_cm,0)) AS margin_before_store, round(c.fixed_cost) AS store_cost,&#10;round((coalesce(o.variable_cm,0)-c.fixed_cost)/nullif(o.night_orders,0),2) AS cm_per_night_order&#10;FROM city_cost c LEFT JOIN city_orders o USING(city) ORDER BY cm_per_night_order NULLS FIRST;</pre></td><td><b>Hyderabad</b> ₹-54.67 per night order (then Gurugram ₹-53.49, Mumbai ₹-12.34, Bengaluru ₹-4.69)<br><i>Assumptions:</i> Same margin definition as Q6. City store cost = night-enabled stores × nights since launch × ₹2,300, so empty store-nights are included.</td></tr><tr><td><b>Q8</b><br>Night repeat rate: of customers with a night order since launch, what % placed 2 or more?</td><td><pre>WITH c AS (SELECT customer_id, count(*) AS n FROM order_econ WHERE post_launch AND is_night GROUP BY 1)
SELECT count(*) AS night_customers, count(*) FILTER (n&gt;=2) AS repeat_customers, round(100.0*count(*) FILTER (n&gt;=2)/count(*),2) AS night_repeat_pct FROM c;</pre></td><td><b>85.72%</b> (7,687 of 8,968 customers)<br><i>Assumptions:</i> Customers with ≥1 delivered night order since launch; repeat = ≥2 night orders.</td></tr><tr><td><b>Q9</b><br>Refund rate (refunded GMV as % of GMV) for night and day orders since launch.</td><td><pre>SELECT CASE WHEN is_night THEN &#x27;night&#x27; ELSE &#x27;day&#x27; END AS band, round(sum(refund_gmv)) AS refunded_gmv, round(sum(gmv)) AS gmv, round(100.0*sum(refund_gmv)/sum(gmv),2) AS refund_rate_pct FROM order_econ WHERE post_launch GROUP BY 1 ORDER BY 1 DESC;</pre></td><td>Night <b>2.72%</b>, day <b>1.81%</b> (refunded GMV ÷ delivered GMV)<br><i>Assumptions:</i> Refunds are attached to the parent order, so a refund stamped 6 h later still counts in the parent's band.</td></tr><tr><td><b>Q10</b><br>How many duplicate order rows did you remove?</td><td><pre>SELECT (SELECT count(*) FROM nontest)-(SELECT count(*) FROM dedup) AS duplicate_rows_removed,
       (SELECT count(*) FROM nontest)-(SELECT count(*) FROM (SELECT DISTINCT * FROM nontest)) AS exact_duplicates;</pre></td><td><b>3,685</b> rows (1,127 exact copies + 2,558 same order logged by app and legacy POS)<br><i>Assumptions:</i> Counted after dropping test orders; one row kept per order_id, app record preferred.</td></tr><tr><td><b>Q11</b><br>How many raw rows have timestamps in UTC?</td><td><pre>SELECT count(*) AS raw_rows_utc, count(*) FILTER (NOT is_test) AS excluding_test FROM stage WHERE was_utc;</pre></td><td><b>102,224</b> raw rows (101,970 excluding test rows)<br><i>Assumptions:</i> Legacy POS timestamps carry a 'Z' suffix = UTC; app timestamps are IST.</td></tr><tr><td><b>Q12</b><br>Experiment: night orders per assigned user in the free-delivery and control groups since launch, and the % lift.</td><td><pre>WITH n AS (SELECT experiment_group g, count(*) AS night_orders FROM order_econ WHERE post_launch AND is_night GROUP BY 1),
     a AS (SELECT experiment_group g, count(*) AS users FROM assign GROUP BY 1)
SELECT a.g AS experiment_group, a.users, n.night_orders, round(n.night_orders*1.0/a.users,4) AS night_orders_per_user,
       round(100.0*((SELECT night_orders*1.0/users FROM n JOIN a USING (g) WHERE g=&#x27;free_delivery&#x27;)/(SELECT night_orders*1.0/users FROM n JOIN a USING (g) WHERE g=&#x27;control&#x27;)-1),2) AS lift_pct_free_vs_control
FROM a JOIN n USING (g) ORDER BY 1;</pre></td><td>Free delivery <b>0.7467</b>, control <b>0.6501</b> night orders per assigned user; lift <b>+14.85%</b><br><i>Assumptions:</i> Users = everyone assigned (free delivery 21,098; control 20,902), including those with no order. Delivered night orders since launch ÷ assigned users.</td></tr></table>

# 4. Experiment readout (M4)

**Design.** 42,000 customers assigned on 28 Sep (21,098 free delivery, 20,902 control). Free delivery waives the night fee; control pays ₹25 at night (₹15 by day for both). I analyse by intention-to-treat over the 8 post-launch weeks.

**Randomisation.** Sample-ratio test p = 0.34; city mix p = 0.49; pre-launch orders per customer 3.41 vs 3.41 (p = 0.83); pre-launch GMV p = 0.53. One flag: mean signup date differs by 2.95 days against an SD of 115 days (0.03 SD; p = 0.009). This is below the Bonferroni threshold for five checks (0.05 / 5 = 0.01), so it is a statistically detectable imbalance, although small. Adjusting for signup date leaves the results unchanged: night orders +0.097 [+0.067, +0.126], total margin per customer −₹7.8 [−14.0, −1.6]. CUPED adjustment on pre-launch orders and GMV also gives very similar results.

| Metric (per customer, 8 weeks) | Free delivery | Control | Difference [95% CI] | p |
|---|---|---|---|---|
| Night conversion | 21.53% | 21.18% | +0.35 pp [−0.43, +1.14] | 0.38 |
| Night orders | 0.747 | 0.650 | +0.097 (+14.9%) [+0.067, +0.126] | <0.001 |
| Day orders (halo or cannibalisation) | 3.454 | 3.421 | +0.033 [−0.026, +0.091] | 0.28 |
| Night AOV (₹, cluster bootstrap) | 475.5 | 474.5 | +1.0 [−3.9, +5.8] | 0.77 |
| Night margin per order (₹) | 34.4 | 59.1 | **−24.7** [−25.8, −23.6] | <0.001 |
| Night margin per customer (₹) | 25.7 | 38.4 | −12.7 [−14.3, −11.1] | <0.001 |
| **Total margin per customer (₹)** | 354.4 | 362.1 | **−7.8** [−13.9, −1.6] | 0.014 |

Margins are before fixed store cost, because it is the same in both arms.

**Novelty effect.** The weekly lift in night orders is +36.6%, +27.2%, +12.0%, +14.4%, +10.2%, +12.5%, +7.5%, −0.0% for weeks 0–7. The 95% interval for the weekly lift includes zero in weeks 6 and 7 (shaded band in the chart). A customer-by-week regression gives a treatment × week slope of −0.0034 orders per customer per week (CI −0.0043 to −0.0025, p < 0.001). Weeks 0–3: +22% (CI +0.055 to +0.089 orders); weeks 4–7: +7.5% (CI +0.008 to +0.041). A decay fit puts the long-run lift at ~3%. Control-arm weekly night conversion is flat (6.6–7.2%), so there is no habit building without the subsidy.

![](fig_novelty.png)

**Could this result be wrong?** Yes, in specific ways: (1) eight weeks, and the lift is still positive on average in weeks 4–7, so the long-run lift could be above zero, though it cannot overcome a ₹25 per order cost with a lift near 7%; (2) we measure behaviour while the subsidy is on, not after it ends, so habit after withdrawal is not observed; (3) intention-to-treat dilutes the effect of customers who never saw a night store; (4) margin depends on my cost assumptions (section 2); (5) the cost per night order and the store-night overheads are assumed equal across arms, and the reason for the signup-date imbalance is unknown, although adjusting for it does not change the results.

**Repeat rate is not proof of habit.** 85.72% of night customers ordered at night at least twice (Q8). This describes customers who already use night delivery. It does not show that free delivery creates new night users (conversion difference +0.35 pp, not significant) or that night ordering is growing.

# 5. Decision

**Why nights lose money.** Stores average 32.7 night orders per store per night against a break-even of 50.1. Night margin before store cost is ₹13.46 lakh; store cost is ₹20.61 lakh.

| City | Night margin per order, today | Orders per store-night, today | Break-even, today | Action |
|---|---|---|---|---|
| Bengaluru | −₹4.69 | 45.0 | 49.5 | Keep |
| Mumbai | −₹12.34 | 40.1 | 51.0 | 4-week probation |
| Gurugram | −₹53.49 | 23.4 | 51.3 | Pause |
| Hyderabad | −₹54.67 | 22.6 | 48.8 | Pause |

**Why Bengaluru stays although it is below break-even today.** Today's figures include free delivery for about half of customers. The scenario below charges everyone the ₹25 night fee and takes order volume from the control group, scaled to all 42,000 customers (`src/scenarios.py`).

| City | Orders per store-night | Break-even | Margin per order | 8-week result |
|---|---|---|---|---|
| Bengaluru | 42.4 | 39.1 | +₹4.6 | +₹0.44 lakh |
| Mumbai | 36.5 | 39.0 | −₹4.1 | −₹0.33 lakh |
| Gurugram | 21.4 | 39.6 | −₹49.4 | −₹2.37 lakh |
| Hyderabad | 21.6 | 37.6 | −₹45.5 | −₹2.20 lakh |

All four cities together would lose about ₹4.46 lakh over 8 weeks. Bengaluru and Mumbai alone would make about ₹0.11 lakh. Bengaluru's margin of safety is small, and this is a scenario, not a forecast: it assumes customers who lose free delivery behave like the control group.

**What would change the decision.** Bengaluru: pause if orders fall below break-even after the fee returns. Mumbai: keep only if it reaches about 39 orders per store-night within the 4 weeks. Gurugram and Hyderabad: revisit only with a much cheaper night model, such as fewer stores or shorter hours.

# 6. Bonus

**Do night users order more by day?** No. Customers who ever ordered at night place 0.43 day orders per week, the same as everyone else (0.43), both before and after launch, in both arms. The free-delivery arm's day orders are not significantly higher (+0.03, p = 0.28).

**4-week night demand forecast (23 Nov–20 Dec).** Weekly seasonality from the last 6 weeks, control-arm level held flat, free-delivery lift decayed (exponential fit, a = 0.33, b = 0.40, floor 3%). Status quo: ~3,500 orders per week (3,502–3,518; interval ±5.6%); everyone pays ₹25: ~3,443 per week; everyone free: ~3,560–3,590. This is a simple level-and-seasonality model without a formal backtest: the interval comes from week-to-week variation in the control rate.

![](fig_forecast.png)

# 7. Dashboard

Live at <https://zippto-nightowl-2026.streamlit.app/>. Each page answers one question.

| Page | What it shows |
|---|---|
| Verdict | Headline numbers, the recommendation and the action for each city |
| Why it loses | Per-order waterfall, city losses, break-even, margin by hour, on-time and refunds |
| Will it grow? | Repeat rate, free-delivery lift and its fade, margin effect, weekly trend |
| What if? | Sliders for store cost, extra margin per order and night order volume; each city's result updates |
| Explore | Filters for city, hour band, week range, experiment group and store |
| Data quality | Cleaning steps and definitions |

The What-if page is arithmetic on since-launch averages. It does not predict how customers react. At its starting positions it gives the reported −₹7.15 lakh.

# 8. Reproduce
`python src/run_all.py <raw_dir>` rebuilds everything (DuckDB SQL in `sql/`, Python in `src/`). Cleaning, margin and question SQL: `sql/01_clean.sql`, `02_unit_economics.sql`, `03_questions.sql`. Experiment: `src/experiment.py`. Dashboard: `dashboard/app_streamlit.py` (live version), run with `python -m streamlit run dashboard/app_streamlit.py`.
