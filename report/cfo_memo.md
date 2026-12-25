---
title: "CFO memo: Zippto Night Owl"
---
**To:** CFO  **Re:** Midnight–4 AM delivery (4 cities, 16 stores, 8 weeks since 28 Sep 2026)

## Decision
**Stop the free night delivery now, and keep night service only in Bengaluru (and Mumbai on a 4-week probation). Pause Gurugram and Hyderabad nights.** Night orders are profitable per order but lose money once the fixed store cost is counted. Free delivery does not fix that, and its volume lift has faded.

## Three pieces of evidence
1. **Nights lose ₹7.15 lakh (₹12.8k per night).** A night order earns ₹46 after rider (₹58) and packaging (₹7), but a day order earns ₹95. The ₹2,300 per store-night fixed cost then takes ₹70 per order, because stores average 32.7 night orders against a break-even of 50. Fully loaded: **−₹24 per night order**, against **+₹95 per day order**. Bengaluru −₹5, Mumbai −₹12, Gurugram −₹54, Hyderabad −₹55.
2. **Free delivery costs ₹25 per order and buys a fading lift.** Free-delivery customers placed 14.9% more night orders over 8 weeks (CI +0.067 to +0.126 orders per customer), but the weekly lift fell from **+37% in week 0 to about 0% in week 7** (trend p < 0.001). Night conversion is not significantly different (+0.35 pp, CI −0.4 to +1.1). Margin per night order is ₹34 against ₹59 in control (diff −₹24.7, CI −25.8 to −23.6). **Total margin per customer is ₹7.8 lower** (CI −13.9 to −1.6, p = 0.014).
3. **No habit or day-time halo yet.** Control-group night ordering is flat across the 8 weeks, so nothing is compounding. Customers who order at night order the same amount by day (0.43 per week) as those who don't, before and after launch. The free-delivery group's day orders are not significantly higher (+0.03 per customer, p = 0.28).

## What it is worth
If everyone pays the ₹25 night fee and volume stays at the control group's level, the 8-week result moves from **−₹7.15 lakh** to **about −₹4.5 lakh** across all four cities, and to **about +₹0.1 lakh** if only Bengaluru and Mumbai run nights. Bengaluru alone is +₹0.4 lakh. That is an improvement of roughly **₹3.8 lakh a month**. Gurugram and Hyderabad run ~22 orders per store-night against a break-even of ~39 and would need nearly double the volume.

## Risks
- **Eight weeks is short.** The week 4–7 lift is still +7.5% on average, though it is zero in week 7. Re-read the lift after another 4 weeks.
- **Cost assumptions.** If cancelled night orders still incur rider and packaging cost, the loss grows by ₹0.8 lakh. Each refund reverses the 22% goods margin on the refunded GMV. Store cost is taken as ₹2,300 per store per night for all 56 nights.
- **Customer reaction is unmeasured.** Restoring a ₹25 fee takes a perk away from half the night users. The control group already pays it, so we expect control-like volume, but churn is untested.
- **Strategic value.** The case for nights rests on brand or future habit. The data shows no habit yet. A cheaper night model (fewer stores or hours) is the lever to test next.

*Detail: report, SQL and dashboard. Dashboard: <https://zippto-nightowl-2026.streamlit.app/>*
