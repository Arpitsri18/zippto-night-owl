# AI Judgment (M7)

## My Role in the Project

I was responsible for taking this project from the initial plan through development, testing and deployment. I used AI to help with much of the coding and drafting, but I made the main decisions about what to build and how to present it.

For the dashboard, I wanted something straightforward. I chose to give each business question its own page so that someone looking at the results would not have to work through code or a crowded screen. I tried different chart ideas in Flourish first, then used those experiments to guide the charts I built into the dashboard.

I ran the full pipeline locally and checked that the outputs were consistent. I also compared the SHA-256 hashes of the v1 and v1.1 datasets; all six files matched. I tested the dashboard, deployed it on Streamlit Cloud, and managed the Git commits and pushes. Along the way, I kept referring back to the project brief to check that I had covered the requirements.

## How I Used AI

I mainly used Claude when I needed help writing or improving code. That included SQL queries, data cleaning, experiment analysis and parts of the dashboard. It also helped me put together early drafts of the report, CFO memo and README.

My process was not to take the first answer and use it as-is. I explained the requirements, reviewed what Claude produced and asked for changes when the result did not fit the project. AI helped me move faster, but I still needed to understand the work and decide whether it was right.

## How I Checked the Results

I did not want to judge the project only by whether the dashboard looked correct. I ran it myself and compared its figures with the output CSVs and the report. I also read through the SQL and Python code to follow the calculations.

I used AI for extra cross-checks, including reconciling the row counts from 340,249 raw rows to 325,642 cleaned order rows (316,981 delivered), recalculating Q1-Q12 independently, and checking a dashboard filter combination against a separate calculation. These checks were useful, but I treated the final verification as my responsibility.

## Where AI Got Things Wrong

1. Signup-date statistical significance. The two experiment groups differed in their average signup dates, with a p-value of 0.0088. An early AI-written draft called that difference insignificant after applying a Bonferroni correction for five checks. That was wrong: the corrected threshold is 0.05 / 5 = 0.01, and 0.0088 is below 0.01.

A later AI review identified the error, and I corrected the report. The final interpretation is more precise: the difference was statistically significant but small, at 0.03 standard deviations. Adjusting for signup date did not change the overall conclusions.

2. Duplicate-row count. The first SQL query in the data-quality check found only one exact duplicate row, which disagreed with the pandas result. After reviewing the query, the issue turned out to be how the rows had been grouped. I replaced the query, which found 1,127 exact duplicate rows after test rows were removed. Another 2,558 rows were the same order logged by both the app and the legacy POS, so 3,685 duplicate rows were removed in total.

These two mistakes were a useful reminder that a convincing-looking answer is not necessarily a correct one. I needed to check the logic, not just the final number.

## Assumptions in the Analysis

The cost sheet gave the 22% goods margin, the packaging cost and the night-store cost of 2,300 rupees per store per night. I had to make two assumptions:

- Cancelled orders carry no rider or packaging cost.
- Refunds reverse the 22% goods margin on refunded GMV, while the delivery fee is retained.

These two are modelling choices, not costs observed in the data.

## What I Learned

The most important lesson for me was that using AI well still requires judgment. I had to be clear about the goal, choose a dashboard design, understand the calculations and notice when something did not add up.

Claude was genuinely helpful, especially for implementation and first drafts. But the mistakes in the statistical interpretation and duplicate count showed me why review matters. I see AI as a tool that supports my work, not something that replaces my responsibility for the final result.
