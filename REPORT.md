# Zippto Night Owl: report

Dashboard: <https://zippto-night-owl.streamlit.app/>. Decision: [MEMO.md](MEMO.md). Answers and queries: [answers.md](answers.md).

## M1 Data quality
| Issue | Rows affected | Fix |
|---|---|---|
| Duplicate rows (same order_id and status, incl. copies from both source systems) | 3,702 | Keep one per order_id + status |
| Test orders (customer C_TEST_QA, is_test) | 917 raw, 900 after de-duplication | Removed |
| UTC timestamps (all legacy_pos, "Z" suffix) | 102,224 | +5:30 to IST |
| City spellings (Bombay, BLR, Hyd, Gurgaon, lower case, trailing space) | 102,359 raw rows not canonical | Mapped to 4 cities |
| Refunds as negative REFUNDED rows | 10,005 after cleaning | Joined to the parent order (all match) |
| Cancelled orders | 8,661 after cleaning | Excluded |

Counts: 340,249 raw → 336,547 de-duplicated → 335,647 without test orders → 316,981 delivered.

### Before and after

| Measure | Before | After |
|---|---|---|
| Rows after removing duplicates | 340,249 | 336,547 |
| Rows after removing test orders | 336,547 | 335,647 |
| Rows after removing refund rows (amounts kept on parent order) | 335,647 | 325,642 |
| Rows after removing cancelled orders | 325,642 | 316,981 |
| Rows still in UTC | 102,224 | 0 |
| Distinct city values | 13 | 4 |

Also checked: no non-refund row has zero or negative GMV, and every delivered order has a positive delivery time.

Judgement call: refunds are stamped 6 hours after their order, so each is counted in the parent order's night/day and period.

## M2 Unit economics
Per delivered order: 22% × (GMV − discount) + delivery fee − rider (by IST hour) − ₹7 packaging − night store share. Store cost is ₹2,300 × 16 night stores × 56 nights, including idle nights, spread over each city's night orders.

| Since launch, ₹/order | 00–04 | 04–06 | 06–12 | 12–17 | 17–22 | 22–24 |
|---|---|---|---|---|---|---|
| Contribution | −21.52 | no orders | 97.61 | 98.88 | 97.58 | 90.02 |

| City, ₹/order | Night | Day |
|---|---|---|
| Bengaluru | −1.77 | 96.98 |
| Mumbai | −9.41 | 97.14 |
| Gurugram | −50.65 | 97.63 |
| Hyderabad | −52.14 | 97.14 |

### Build-up by city and hour band (since launch, ₹ per order)

| City | Band | Orders | GMV | Discount | Net revenue | Rider | Packaging | Store | Contribution |
|---|---|---|---|---|---|---|---|---|---|
| Bengaluru | 00-04 | 10,070 | 477.32 | 10.74 | 114.39 | 58.00 | 7.00 | 51.16 | -1.77 |
| Bengaluru | 06-12 | 10,267 | 573.55 | 11.27 | 138.70 | 34.00 | 7.00 | 0.00 | 97.70 |
| Bengaluru | 12-17 | 13,182 | 582.58 | 12.12 | 140.50 | 34.00 | 7.00 | 0.00 | 99.50 |
| Bengaluru | 17-22 | 20,273 | 570.53 | 11.56 | 137.97 | 34.00 | 7.00 | 0.00 | 96.97 |
| Bengaluru | 22-24 | 4,957 | 570.44 | 12.02 | 137.85 | 42.00 | 7.00 | 0.00 | 88.85 |
| Gurugram | 00-04 | 5,239 | 471.39 | 10.92 | 112.68 | 58.00 | 7.00 | 98.34 | -50.65 |
| Gurugram | 06-12 | 5,413 | 575.99 | 11.79 | 139.12 | 34.00 | 7.00 | 0.00 | 98.12 |
| Gurugram | 12-17 | 7,121 | 581.65 | 11.96 | 140.33 | 34.00 | 7.00 | 0.00 | 99.33 |
| Gurugram | 17-22 | 10,625 | 575.86 | 12.07 | 139.04 | 34.00 | 7.00 | 0.00 | 98.04 |
| Gurugram | 22-24 | 2,611 | 575.90 | 11.07 | 139.26 | 42.00 | 7.00 | 0.00 | 90.26 |
| Hyderabad | 00-04 | 5,061 | 478.21 | 11.08 | 114.65 | 58.00 | 7.00 | 101.80 | -52.14 |
| Hyderabad | 06-12 | 5,523 | 570.68 | 11.85 | 137.94 | 34.00 | 7.00 | 0.00 | 96.94 |
| Hyderabad | 12-17 | 7,035 | 575.41 | 11.29 | 139.11 | 34.00 | 7.00 | 0.00 | 98.11 |
| Hyderabad | 17-22 | 10,467 | 575.75 | 12.14 | 138.99 | 34.00 | 7.00 | 0.00 | 97.99 |
| Hyderabad | 22-24 | 2,556 | 581.59 | 11.73 | 140.37 | 42.00 | 7.00 | 0.00 | 91.37 |
| Mumbai | 00-04 | 8,973 | 472.94 | 10.77 | 113.01 | 58.00 | 7.00 | 57.42 | -9.41 |
| Mumbai | 06-12 | 9,342 | 573.71 | 11.81 | 138.62 | 34.00 | 7.00 | 0.00 | 97.62 |
| Mumbai | 12-17 | 12,097 | 576.83 | 11.42 | 139.39 | 34.00 | 7.00 | 0.00 | 98.39 |
| Mumbai | 17-22 | 18,382 | 574.08 | 11.62 | 138.74 | 34.00 | 7.00 | 0.00 | 97.74 |
| Mumbai | 22-24 | 4,532 | 577.30 | 11.82 | 139.41 | 42.00 | 7.00 | 0.00 | 90.41 |

Nights are not margin-positive. Break-even at current mix needs about 42,300 night orders per 8 weeks against 29,343 (+44%).

## M4 Experiment (free_delivery 21,098 vs control 20,902)
**Randomisation:** split p=0.34, city p=0.49, pre-launch orders p=0.83, pre-launch GMV p=0.53. Signup date differs slightly (KS p=0.02); pre-period behaviour is balanced, so I treat it as minor. Night fee was ₹25 for control and ₹0 for treatment, as designed.

| Per assigned user, 8 weeks | Control | Free | Difference (95% CI) | p |
|---|---|---|---|---|
| Conversion to any night order, % | 21.18 | 21.53 | +0.35 pp (−0.43, 1.14) | 0.38 |
| Night orders | 0.650 | 0.747 | +0.097 (0.067, 0.126) | <0.001 |
| Day orders | 3.421 | 3.454 | +0.033 (−0.026, 0.091) | 0.28 |
| Night AOV, ₹ | 474.5 | 475.5 | +1.0 (−4.2, 6.2) | 0.71 |
| Night contribution before store cost, ₹ | 40.30 | 27.82 | −12.48 (−14.16, −10.80) | <0.001 |
| All-day contribution before store cost, ₹ | 371.84 | 364.37 | −7.47 (−13.77, −1.16) | 0.02 |

Welch intervals on per-user values (zero-order users included); AOV uses the delta method. Secondary metrics are not corrected for multiple tests, so the p=0.02 result is moderate evidence.

**Novelty:** weekly lift in weeks 9–16 (%): 37, 27, 12, 14, 10, 13, 7, 0. Downward trend of 4.3 points per week (p=0.002). The 8-week average of 14.9% overstates the lasting effect.

**Could it be wrong?** Users may share households or see each other's offer; weekly points are noisy (standard error about 4 points); and one 8-week window cannot show whether habits return later.

## M5 Dashboard
`app.py`: filters for city, hour band, week and group; six KPIs; weekly trends; city → store → order drill-down.

## Bonus
**Do night users order more by day?** No evidence. Day orders per week went 0.432 → 0.430 for night adopters and 0.425 → 0.430 for others. This comparison is observational; the randomised day-order difference above is also not significant.

**4-week forecast:** about 3,570 night orders a week (weekday average of the last 28 days; see data/forecast.csv). Backtest error on the last 14 days is 3.7%, about the same as a flat naive baseline (3.6%), so it claims no skill beyond that. It ignores holidays.

**Ask the data:** the dashboard turns a typed question into SQL with Gemini, shows the SQL, and runs it read-only on the cleaned orders. Free text needs an API key; three example questions work without one. Generated SQL can be wrong, so it is displayed for checking.

## M7 AI judgment
I used Claude as a support tool during the project, mainly for debugging SQL, checking analytical approaches and exploring ways to present the results. The data cleaning decisions, metric definitions, interpretation and final recommendations were reviewed and decided by me.

**How I checked AI's output:**
- Compared duplicate records field by field rather than relying on automatic deduplication.
- Checked the UTC-to-IST conversion against order patterns around midnight.
- Verified refund-to-order matching and contribution calculations against the source cost sheet.
- Cross-checked dashboard outputs with the underlying cleaned data.

**Where AI was wrong:**
The first forecast used a linear trend with weekday effects. Its holdout error was 4.6%, worse than the 3.6% naive baseline. It extrapolated the fading launch effect, so I rejected it and used a weekday-average forecast instead.

**Takeaway:** AI helped with implementation and debugging, but I relied on the data and validation checks to make the final analytical decisions.
