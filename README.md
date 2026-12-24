# Zippto Night Owl: are late-night orders making or losing money?

**Live dashboard:** https://zippto-nightowl-2026.streamlit.app/
**Report:** [report/report.pdf](report/report.pdf) · **CFO memo:** [report/cfo_memo.pdf](report/cfo_memo.pdf)

## Answer
A night order (00:00–04:00 IST) earns ₹46 before store cost but loses **₹24.36** once the ₹2,300 per store per night is included. A day order earns ₹94.88. Over 56 nights the night loss is **₹7.15 lakh**.

Free delivery raised night orders per user by 14.85%, but the weekly lift fell from +37% to about 0% and total margin per customer was 2.1% lower.

**Recommendation:** end free night delivery, keep nights in Bengaluru, run Mumbai on a 4-week probation, and pause Gurugram and Hyderabad.

## The 12 answers
Since launch = on or after 28 Sep 2026, cleaned delivered orders.

| Q | Question | Answer |
|---|---|---|
| 1 | Delivered orders, all 16 weeks | 316,981 |
| 2 | Net GMV by city | Bengaluru ₹32,123,772; Mumbai ₹29,164,027; Gurugram ₹17,017,373; Hyderabad ₹16,815,853 |
| 3 | Night share of orders | 16.89% |
| 4 | Average order value, night / day | ₹475.08 / ₹575.30 |
| 5 | On-time, night / day | 80.31% / 66.58% |
| 6 | Contribution margin per order, night / day | −₹24.36 / ₹94.88 |
| 7 | Worst city per night order | Hyderabad, −₹54.67 |
| 8 | Night repeat rate | 85.72% |
| 9 | Refunded GMV, night / day | 2.72% / 1.81% |
| 10 | Duplicate rows removed | 3,685 |
| 11 | Raw rows with UTC timestamps | 102,224 |
| 12 | Night orders per user, free delivery / control | 0.7467 / 0.6501 (+14.85%) |

Queries: [sql/03_questions.sql](sql/03_questions.sql). Results: `outputs/`.

## Run the dashboard
    pip install -r requirements.txt
    python -m streamlit run dashboard/app_streamlit.py

## Rebuild the analysis
Raw data is not committed. Unzip the release into `raw/`, then:

    pip install -r requirements-pipeline.txt
    python src/run_all.py raw

## Layout
| Folder | Contents |
|---|---|
| `sql/` | Cleaning, unit economics and question queries (DuckDB) |
| `src/` | Pipeline, experiment analysis, scenarios, forecast |
| `outputs/` | Result tables |
| `dashboard/` | Streamlit app (`app_streamlit.py`) |
| `report/` | Report and CFO memo |

## Main assumptions
- Margin = 22% × (GMV − discount) + delivery fee − refund reversal − rider (₹58 night, ₹34 day, ₹42 for 22:00–24:00) − ₹7 packaging − night store cost.
- Cancelled orders carry no cost.
- Store cost applies to all 896 night store-nights.
