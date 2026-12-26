# Zippto Night Owl: are late-night orders making or losing money?

**India AI Open · Round 2 · Data Analyst (Gen AI) · Build**
Data: 340,249 raw order rows, 3 Aug – 22 Nov 2026 (16 weeks). Night = 00:00–04:00 IST, launched 28 Sep in 4 cities.
Live dashboard: [zippto-night-owl-kk.streamlit.app/dashboard](https://zippto-night-owl-kk.streamlit.app/dashboard) · Repository: [kkcherryk/zippto-night-owl](https://github.com/kkcherryk/zippto-night-owl) · Rebuild everything: `python build.py && python analysis/run_all.py`

<!-- MEMO START -->

## CFO memo

**To:** CFO · **Re:** Should Zippto keep late-night delivery? · **Data:** 8 weeks since launch, 42,000 customers

**Decision: don't scale night delivery and don't kill it everywhere. End free delivery now, close nights in Gurugram
and Hyderabad, and keep Bengaluru and Mumbai at a ₹25 fee for one more 12-week test.**

**Evidence**

1. **Night orders lose money once the night store is paid for.** A night order earns ₹45.87 before the
   ₹2,300-a-night store cost and −₹24.36 after it (a day order earns ₹94.88). Night delivery lost
   **−₹7.15 lakh** in 8 weeks (≈ −₹46.47 lakh a year). A store needs about **39 orders a night** to break even at
   a ₹25 fee. Bengaluru (45) and Mumbai (40) are close; Gurugram (23) and Hyderabad (23) are
   nowhere near, and account for **−₹5.57 lakh** of the loss.
2. **Free delivery loses money and its effect is fading.** In the randomised test it raised night orders per customer
   by +14.9%, but it did **not** create new night customers (+0.35 points, p = 0.377). The lift fell from
   +37% in week 1 to 0% in week 8. Net effect: **−₹7.75 contribution per customer** over 8 weeks (95% CI −₹13.93 to
   −₹1.57, p = 0.014), about **−₹1.64 lakh** across the free-delivery half.
3. **There's no sign yet of the "habit" Growth expects.** Customers pushed into more night orders did not order more in
   the day: +0.033 day orders per customer (95% CI -0.009 to +0.082, p = 0.112). Day volume per week
   was flat before and after launch (17,907 vs 18,048).

**What it's worth:** Bengaluru + Mumbai with a ₹25 fee for everyone is about break-even (₹0.16 lakh per 8 weeks). Closing at
2 AM instead of 4 AM could make it **₹2.35 lakh**, but only if the ₹2,300 store cost scales with hours open; if it's a
fixed nightly cost, closing early makes things worse (−₹2.80 lakh).

**Risks / what would change my mind**
- 8 weeks is short for habits. A 12-week city holdout would measure long-run day spillover properly.
- The store-cost structure (hourly vs fixed) decides the closing-hour call. Needs confirming with Finance.
- Closing two cities may cost some brand goodwill. Our data can't measure that.

**Next step:** switch off free delivery and Gurugram/Hyderabad nights from 1 Jan; review Bengaluru/Mumbai store-nights
weekly against the break-even line of 39 orders.

<!-- MEMO END -->

---

## 1. Data quality (M1)

All counts below are computed by `sql/99_checks/01_dq_issue_log.sql`; nothing was typed by hand.

|   # | Issue                                                                                |   Rows affected | Fix                                                                                                                                                            |   Rows before |   Rows after |
|----:|:-------------------------------------------------------------------------------------|----------------:|:---------------------------------------------------------------------------------------------------------------------------------------------------------------|--------------:|-------------:|
|   1 | Test orders (customer C_TEST_QA, is_test = True)                                     |             917 | Removed: not real customers, not in customers table                                                                                                            |       340,249 |      339,332 |
|   2 | City written 13 ways (Bombay, BLR, Gurgaon, Hyd, lower case, trailing spaces)        |         102,084 | Trimmed spaces and mapped to canonical cities (ref_city_map); 13 spellings -> 4 cities                                                                         |       339,332 |      339,332 |
|   3 | Mixed time zones: legacy_pos timestamps are UTC (...Z), app is IST                   |         101,970 | Converted legacy_pos to IST (+5h30). Without this, 28,355 orders would be called night instead of 30,596 (16,043 orders switch between night and day)          |       339,332 |      339,332 |
|   4 | Duplicate order rows (same order_id twice)                                           |           3,685 | Kept one row per order_id (app copy preferred). 1,127 were exact copies; the rest differed only in city spelling / time zone and are identical after steps 2-3 |       339,332 |      335,647 |
|   5 | Refunds stored as separate negative rows (<order_id>-R), stamped 6 h after the order |          10,005 | Moved to a refund table and netted off the original order (Rs 3,374,553 total). Booked at their own time, all 10,005 would land in a different hour band       |       335,647 |      325,642 |
|   6 | Cancelled orders carry GMV but were never delivered                                  |           8,661 | Excluded from revenue and margin; kept for funnel / cancellation rate                                                                                          |       325,642 |      316,981 |

**From 340,249 raw rows to 325,642 real orders, of which 316,981 were delivered and used for margin.**

Decisions worth explaining:
- **Fix order matters.** Duplicate pairs differ only in city spelling or time zone, so cities and time zones are fixed
  first. Otherwise the two copies look different and both survive.
- **Time zones.** `legacy_pos` writes UTC with a `Z`; the app writes IST. The midnight window is defined in IST, so this
  decides which orders count as night.
- **Refunds go to the original order.** Every refund row is stamped exactly 6 hours after its order. Booking it at the
  refund time would move a 1 AM order's refund to 7 AM, making night look better than it is.
- **Cancelled orders** carry GMV but were never delivered: excluded from revenue and margin.
- **City values with trailing spaces** (`"bengaluru "`) were a hidden extra issue, caught because an integrity check showed
  orders whose city didn't match their store.

Integrity checks after cleaning (all should be 0):

| Check                                                                      |   Rows found |
|:---------------------------------------------------------------------------|-------------:|
| Orders whose customer is not in customers                                  |            0 |
| Orders whose store is not in stores                                        |            0 |
| Order city differs from its store city (after cleaning)                    |            0 |
| Night orders at stores that are not night-enabled                          |            0 |
| Night orders before launch (28 Sep)                                        |            0 |
| Refund rows with no matching original order                                |            0 |
| Duplicate pairs that still differ after cleaning (amounts / time / status) |            0 |
| Delivered orders missing delivered_minutes                                 |            0 |
| Experiment users not in customers                                          |            0 |

## 2. Unit economics (M2)

Contribution margin per delivered order, from the cost sheet:

```
GMV − discount − refund                = net goods value
× 22% gross margin on goods            = goods margin
+ delivery fee                         = net revenue
− rider cost (₹58 at 00–04, ₹42 at 04–06 and 22–24, ₹34 otherwise)
− packaging ₹7                         = margin before store cost
− night store cost (₹2,300 per night-enabled store per night ÷ that night's delivered orders)
                                       = contribution margin
```

![Margin waterfall](charts/margin_waterfall.png)

**By hour band (post-launch, all cities):**

| Hour band           |   Orders |   AOV ₹ |   Net revenue ₹ |   Rider ₹ |   Night store ₹ |   Margin / order ₹ |   Total margin ₹ |
|:--------------------|---------:|--------:|----------------:|----------:|----------------:|-------------------:|-----------------:|
| 1 Night (00-04)     |   29,343 |  475.08 |          110.87 |     58    |           70.23 |             -24.36 |         -714,893 |
| 2 Morning (04-11)   |   21,782 |  573.79 |          136.25 |     34    |            0    |              95.25 |        2,074,696 |
| 3 Afternoon (11-17) |   48,198 |  578.18 |          137.34 |     34    |            0    |              96.34 |        4,643,257 |
| 4 Evening (17-22)   |   59,747 |  573.48 |          136.34 |     34    |            0    |              95.34 |        5,696,427 |
| 5 Late (22-24)      |   14,656 |  575.48 |          136.68 |     42    |            0    |              87.68 |        1,285,102 |
| All hours           |  173,726 |  558.37 |          132.33 |     38.73 |           11.86 |              74.74 |       12,984,589 |

**Night, by city:**

| City      |   Night orders |   Margin before store ₹ |   Store cost / order ₹ |   Margin / order ₹ |   Orders / store-night |   Break-even orders |   Night profit, 8 wk ₹ |
|:----------|---------------:|------------------------:|-----------------------:|-------------------:|-----------------------:|--------------------:|-----------------------:|
| Bengaluru |          10070 |                    46.5 |                   51.2 |               -4.7 |                   45   |                49.5 |                -47,253 |
| Mumbai    |           8973 |                    45.1 |                   57.4 |              -12.3 |                   40.1 |                51   |               -110,718 |
| Hyderabad |           5061 |                    47.1 |                  101.8 |              -54.7 |                   22.6 |                48.8 |               -276,700 |
| Gurugram  |           5239 |                    44.8 |                   98.3 |              -53.5 |                   23.4 |                51.3 |               -280,222 |

**Night, by experiment group:**

| Group         |   Night orders |   AOV ₹ |   Net revenue ₹ |   Margin before store ₹ |   Store cost ₹ |   Margin / order ₹ |
|:--------------|---------------:|--------:|----------------:|------------------------:|---------------:|-------------------:|
| control       |          13589 |  474.54 |          124.13 |                   59.13 |          70.3  |             -11.17 |
| free_delivery |          15754 |  475.54 |           99.43 |                   34.43 |          70.17 |             -35.74 |

**Are night orders margin-positive? No.** Night orders earn ₹45.87 before the store cost, roughly half a day order,
because baskets are smaller (₹475 vs ₹575) and riders cost ₹58 instead of ₹34. The night store then costs
₹70.23 per order at today's volume of 32.7 orders per store-night.

- Break-even is ₹2,300 ÷ margin before store cost: **39 orders per store-night at the ₹25 fee** (₹59.13 per order),
  and **67** with free delivery (₹34.43 per order).
- Within the night, demand falls fast: 13.7 orders per store in the 00:00 hour vs 3.3 in the 03:00 hour.

**Closing-hour scenarios (all cities, current pricing):**

| Night window   | Store cost basis             |   Orders, 8 wk | Night profit, 8 wk   |
|:---------------|:-----------------------------|---------------:|:---------------------|
| 00:00-01:00    | store cost pro-rata to hours |         12,281 | ₹0.49 lakh           |
| 00:00-01:00    | store cost fixed per night   |         12,281 | −₹14.97 lakh         |
| 00:00-02:00    | store cost pro-rata to hours |         21,077 | −₹0.65 lakh          |
| 00:00-02:00    | store cost fixed per night   |         21,077 | −₹10.95 lakh         |
| 00:00-03:00    | store cost pro-rata to hours |         26,380 | −₹3.35 lakh          |
| 00:00-03:00    | store cost fixed per night   |         26,380 | −₹8.51 lakh          |
| 00:00-04:00    | store cost pro-rata to hours |         29,343 | −₹7.15 lakh          |
| 00:00-04:00    | store cost fixed per night   |         29,343 | −₹7.15 lakh          |

**Redesign: Bengaluru and Mumbai only, ₹25 fee for everyone** (volume from the control group, scaled to all customers):

| Close at   | Store cost   |   Orders / store-night | Night profit, 8 wk   |
|:-----------|:-------------|-----------------------:|:---------------------|
| 02:00      | pro-rata     |                   28.6 | ₹2.35 lakh           |
| 02:00      | fixed        |                   28.6 | −₹2.80 lakh          |
| 03:00      | pro-rata     |                   35.7 | ₹1.67 lakh           |
| 03:00      | fixed        |                   35.7 | −₹0.91 lakh          |
| 04:00      | pro-rata     |                   39.7 | ₹0.16 lakh           |
| 04:00      | fixed        |                   39.7 | ₹0.16 lakh           |

## 3. The 12 business questions (M3)

Delivered orders only, using the definitions in the dataset's `questions.md`. The full queries are in the appendix.

**Why question 6 differs from section 2.** Question 6 uses the cost sheet formula exactly as written, which ignores refunds.
Section 2 and the memo also take off the margin lost on refunded goods, so their night figure is about ₹3 lower. The
conclusion is the same either way: night orders lose money.

12 of 12 questions answered. Full results for each are in `outputs/questions/`.

| # | Question | Answer | Query | Notes |
|---|---|---|---|---|
| 1 | How many delivered orders are there after cleaning (all 16 weeks)? | 316,981 | `sql/04_questions/q01.sql` | Test rows, duplicates, refund rows and cancelled orders are not counted. |
| 2 | Net GMV (GMV minus refunds) by city since launch, ranked | 1. Bengaluru ₹32,123,772 · 2. Mumbai ₹29,164,027 · 3. Gurugram ₹17,017,373 · 4. Hyderabad ₹16,815,853 | `sql/04_questions/q02.sql` | Refunds are netted off the order they belong to. Discounts are not deducted. |
| 3 | Share of orders since launch that are night orders (%) | 16.89% (29,343 of 173,726) | `sql/04_questions/q03.sql` |  |
| 4 | Average order value (GMV) of night and of day orders since launch | Night ₹475.08 · Day ₹575.30 | `sql/04_questions/q04.sql` | GMV before discounts and refunds. |
| 5 | On-time % (delivered within the promised minutes) for night and day orders since launch | Night 80.31% · Day 66.58% | `sql/04_questions/q05.sql` | The promise is 15 minutes at night and 10 in the day. |
| 6 | Contribution margin per order for night and day orders since launch | Night −₹21.52 · Day ₹97.17 | `sql/04_questions/q06.sql` | Cost sheet definition: net revenue = 22% of (GMV − discount) + delivery fee. If the margin on refunded goods is also taken off: night −₹24.36, day ₹94.88. |
| 7 | Which city has the most negative contribution margin per night order? | Hyderabad, −₹52.14 per night order | `sql/04_questions/q07.sql` | Then Gurugram −₹50.65, Mumbai −₹9.41, Bengaluru −₹1.77. Hyderabad is also worst if refunds are deducted. |
| 8 | Night repeat rate: of customers with a night order since launch, what % placed 2 or more? | 85.72% (7,687 of 8,968) | `sql/04_questions/q08.sql` |  |
| 9 | Refund rate (refunded GMV as % of GMV) for night and day orders since launch | Night 2.72% · Day 1.81% | `sql/04_questions/q09.sql` | Refunds count in the period of the original order, not 6 hours later when the refund was stamped. |
| 10 | How many duplicate order rows did you remove? | 3,685 | `sql/04_questions/q10.sql` | 3,562 order rows and 123 refund rows, counted after test rows were removed. Including repeats among the test rows, the raw file has 3,702. |
| 11 | How many raw rows have timestamps in UTC? | 102,224 of 340,249 | `sql/04_questions/q11.sql` | Counted on the untouched file. All are from `legacy_pos` and end in Z. |
| 12 | Night orders per assigned user in the free-delivery and control groups since launch, and the % lift | Free delivery 0.7467 · Control 0.6501 · Lift +14.85% | `sql/04_questions/q12.sql` | Every assigned customer counts, including those with no night orders. The lift fades from +37% in week 1 to 0% in week 8. |


## 4. Experiment readout: free delivery vs control (M4)

**Design.** Customers were randomised on 28 Sep (free delivery 21,098, control 20,902). Free-delivery customers pay ₹0 at
night; control pays ₹25; everyone pays ₹15 in the day. Analysis is intent-to-treat over the 8 post-launch weeks, with
every assigned customer included (customers who never ordered count as zero). The primary metric, chosen before looking
at results, is **total contribution per customer before store cost**. Store cost is excluded because it is fixed per
store-night and doesn't change with group.

**4.1 Is the randomisation sound?**

| Check                                             |   Control |   Free delivery |     p |
|:--------------------------------------------------|----------:|----------------:|------:|
| Pre-period orders per user                        |      3.41 |            3.41 | 0.826 |
| Pre-period GMV per user                           |   1972.91 |         1961.78 | 0.534 |
| Pre-period contribution per user                  |    325.97 |          323.37 | 0.393 |
| Tenure at launch (days)                           |    256.57 |          253.62 | 0.009 |
| City mix (chi-square)                             |           |                 | 0.492 |
| Sample ratio 21098 vs 20902 (chi-square vs 50/50) |           |                 | 0.339 |

The split matches 50/50 (p = 0.339), cities are balanced (p = 0.492), and pre-launch behaviour is the same
(pre-period orders p = 0.826). Tenure differs by about 3 days. That's tiny and one of six checks, so likely chance,
and CUPED adjusts for pre-launch behaviour anyway. Compliance: 100% of free-delivery night orders were charged ₹0.

**4.2 Effects**

| Metric                                                            |   Control |   Free delivery |   Difference | Lift   | 95% CI              | p      | CUPED 95% CI        |
|:------------------------------------------------------------------|----------:|----------------:|-------------:|:-------|:--------------------|:-------|:--------------------|
| Night conversion (share of users with >=1 night order)            |     0.212 |           0.215 |        0.004 | +1.7%  | -0.004 to +0.011    | 0.377  |                     |
| Night orders per user                                             |     0.65  |           0.747 |        0.097 | +14.9% | +0.067 to +0.126    | <0.001 | +0.067 to +0.126    |
| Day orders per user                                               |     3.421 |           3.454 |        0.033 | +1.0%  | -0.026 to +0.091    | 0.275  | -0.009 to +0.082    |
| All orders per user                                               |     4.071 |           4.201 |        0.129 | +3.2%  | +0.064 to +0.195    | <0.001 | +0.079 to +0.187    |
| GMV per user (Rs)                                                 |  2272.46  |        2346.43  |       73.967 | +3.3%  | +35.986 to +111.948 | <0.001 | +48.558 to +112.432 |
| Night contribution per user, before store cost (Rs)               |    38.442 |          25.708 |      -12.734 | -33.1% | -14.347 to -11.121  | <0.001 | -14.342 to -11.116  |
| Day contribution per user (Rs)                                    |   323.676 |         328.657 |        4.981 | +1.5%  | -0.987 to +10.950   | 0.102  | +1.409 to +11.400   |
| Total contribution per user, before store cost (Rs) **(primary)** |   362.118 |         354.365 |       -7.753 | -2.1%  | -13.934 to -1.571   | 0.014  | -11.566 to -1.084   |
| Night AOV (Rs, per order)                                         |   474.543 |         475.536 |        0.993 | +0.2%  | -4.189 to +6.175    | 0.707  |                     |
| Guardrail: night on-time %                                        |     0.803 |           0.804 |        0.001 | +0.1%  | -0.008 to +0.010    | 0.822  |                     |
| Guardrail: night refund rate                                      |     0.046 |           0.047 |        0.001 | +2.8%  | -0.004 to +0.006    | 0.599  |                     |
| Guardrail: night cancellation rate                                |     0.039 |           0.042 |        0.003 | +7.8%  | -0.001 to +0.008    | 0.178  |                     |

Methods: Welch t-test with 95% CI for means; two-proportion z-test for rates; 1,000-sample bootstrap CIs agree (see
`outputs/experiment_effects.csv`). **CUPED** uses each customer's pre-launch value to cut noise (up to ~40% variance
reduction on day metrics; none on night metrics, because nobody had night orders before launch). The minimum detectable
effect on the primary metric is about ₹8.83 per customer.

**Reading it:**
- Free delivery made existing night customers order more often (+14.9%, p <0.001). It did not bring in new
  night customers (conversion +0.35 points, p = 0.377).
- Basket size, on-time %, refunds and cancellations didn't change.
- Each extra order gave away ₹25 of fee, so night contribution per customer fell, and total contribution fell by
  **−₹7.75 per customer** (CI −₹13.93 to −₹1.57). That's **−₹1.64 lakh over 8 weeks** (≈ −₹10.63 lakh a year).

**4.3 Novelty effect**

![Weekly effect](charts/experiment_weekly.png)

|   Week |   Control |   Free delivery | Lift   | p      |
|-------:|----------:|----------------:|:-------|:-------|
|      1 |    0.0794 |          0.1084 | +37%   | <0.001 |
|      2 |    0.0789 |          0.1003 | +27%   | <0.001 |
|      3 |    0.0851 |          0.0954 | +12%   | 0.002  |
|      4 |    0.079  |          0.0904 | +14%   | <0.001 |
|      5 |    0.0801 |          0.0883 | +10%   | 0.011  |
|      6 |    0.0815 |          0.0917 | +13%   | 0.002  |
|      7 |    0.0819 |          0.088  | +7%    | 0.062  |
|      8 |    0.0843 |          0.0842 | 0%     | 0.994  |

The lift falls by about -4.3 percentage points a week (p = 0.002). Per customer, the extra night orders went from
0.050 in weeks 1–2 to 0.006 in weeks 7–8 (difference p <0.001). By week 8 the effect is gone. The 8-week
average therefore **overstates** the long-run benefit.

**4.4 By city and tenure**

| Segment               | Metric                           |   Difference | 95% CI            | p      |
|:----------------------|:---------------------------------|-------------:|:------------------|:-------|
| Bengaluru             | Night orders per user            |        0.071 | +0.021 to +0.122  | 0.006  |
| Bengaluru             | Total contribution per user (Rs) |        1.349 | -9.084 to +11.782 | 0.800  |
| Gurugram              | Night orders per user            |        0.137 | +0.067 to +0.208  | <0.001 |
| Gurugram              | Total contribution per user (Rs) |       -5.516 | -19.995 to +8.962 | 0.455  |
| Hyderabad             | Night orders per user            |        0.068 | -0.002 to +0.137  | 0.056  |
| Hyderabad             | Total contribution per user (Rs) |      -23.338 | -37.943 to -8.732 | 0.002  |
| Mumbai                | Night orders per user            |        0.118 | +0.064 to +0.172  | <0.001 |
| Mumbai                | Total contribution per user (Rs) |      -10.274 | -21.783 to +1.234 | 0.080  |
| New (<90 days tenure) | Night orders per user            |        0.004 | -0.095 to +0.102  | 0.943  |
| Tenured (>=90 days)   | Night orders per user            |        0.105 | +0.074 to +0.137  | <0.001 |

Every city shows more night orders. The margin damage is largest in Hyderabad. Newer customers (under 90 days) didn't
respond at all.

**4.5 Could this result be wrong?**
- **Novelty in reverse.** If the habit takes longer than 8 weeks to form, a longer test could look better. We can't rule
  this out; the trend in 4.3 points the other way.
- **Spillover.** Treatment and control customers share riders and stores. If free-delivery orders slowed control
  deliveries, control looks worse. On-time % is equal across groups, so this is unlikely to be large.
- **Multiple metrics.** We report 12 metrics. The primary metric was named first and is significant on its own
  (p = 0.014). Several secondary results would not survive a strict correction, and we don't lean on them.
- **AOV is conditional.** It only covers customers who ordered, so it isn't a randomised comparison. It's shown for
  description only.
- **Cost assumptions.** The rider cost per order is the same whoever pays the fee. If riders are paid per shift, extra
  orders are cheaper than assumed and the loss is smaller.
- **Seasonality.** Diwali falls inside the window. It affects both groups equally, so the comparison holds, but absolute
  levels may not repeat.

## 5. Bonus

### 5.1 Do night customers order more in the day too? (habit / halo)

Comparing night customers to everyone else is biased: heavy customers choose night delivery. A naive
difference-in-differences inside the control group gives -0.062 day orders per customer, with a pre-launch gap already
present. So we use the experiment instead:
- Free delivery randomly pushed some customers into more night orders, so its effect on **day** orders is causal:
  **+0.033** day orders per customer (CUPED 95% CI -0.009 to +0.082, p = 0.112). Not significant.
- **Instrumental-variable estimate:** each extra night order brought 0.34 extra day orders (95% CI -0.28 to +0.95),
  worth ₹32 of day margin (CI −₹26 to ₹90).
- The point estimate is positive but the interval includes zero. A habit benefit can't be ruled out, but it isn't shown
  either, and it would need to be at the top of that range to pay for the night loss.

### 5.2 Four-week night demand forecast

![Forecast](charts/forecast.png)

| Model          | 14-day holdout MAPE   | Chosen   |
|:---------------|:----------------------|:---------|
| Seasonal naive | 3.9%                  | False    |
| ETS            | 3.1%                  | True     |
| SARIMA         | 3.3%                  | False    |

|   Forecast week |   Night orders |   Low (sum of daily 95%) |   High |
|----------------:|---------------:|-------------------------:|-------:|
|               1 |           3544 |                     3237 |   3850 |
|               2 |           3540 |                     3233 |   3846 |
|               3 |           3538 |                     3231 |   3844 |
|               4 |           3536 |                     3230 |   3842 |

The chosen model is **ETS** (holdout MAPE 3.1%). Night demand drifted down from 538 to 510 orders a day
between the first and second four weeks. About **3,544 night orders a week** are expected, or **31.6 per
store-night**, which stays below the 39-order break-even. Weekly ranges are the sum of daily 95% bounds, so they're
conservative.

### 5.3 "Ask the data" chat

The dashboard's *Ask the data* page turns a question into one read-only DuckDB query, runs it, and shows the answer, a
chart and the SQL. Guardrails: SELECT only, one statement, no file access, 500-row limit, and errors are shown, never
hidden. Without an API key it runs in demo mode with preset questions.

### 5.4 Extras
- **Scenario simulator** (dashboard): fee, closing hour, cities, store cost and its basis → 8-week and annual profit, and
  break-even.
- **Store-night drill-down:** city → store → each night's profit → orders.
- **Rider operations:** on-time % by hour, delivery time vs promise, lowest on-time riders.

## 6. Recommendation and next experiment

1. **End free delivery.** It saves about ₹1.64 lakh per 8 weeks, with no measurable loss of night customers.
2. **Close night delivery in Gurugram and Hyderabad.** About 23 orders a night against a break-even near 39; each store
   loses about ₹1,243 a night.
3. **Keep Bengaluru and Mumbai at ₹25** and run a **12-week city-level holdout**: some stores close at 2 AM, some stay
   open to 4 AM, and some charge ₹15. That will measure fee sensitivity, the closing-hour effect and long-run day spillover.
   It needs Finance to confirm whether the ₹2,300 is hourly or fixed.

## 7. AI judgment (M7)

I used an AI assistant (Claude) for most of the building. I set the direction, tried the pages and approved what was
published. This section says what it did, how the work was checked and where it got things wrong.

**Where AI helped**
- It read the 340,000 rows quickly and noticed two things that are easy to miss: every refund is stamped exactly 6 hours
  after its order, and the duplicate rows are the same order saved by two systems.
- It wrote the SQL, the statistics code, the dashboard and the first draft of this report.
- It also suggested the main metric for the experiment and the recommendation. The metric was written down in the plan on
  21 Dec, before any results were calculated.

**How it was checked**
- Rows are counted before and after every cleaning step, and the counts have to add up.
- The margin formula was worked through on one real refunded night order, then tested on all 316,981 orders.
- The 12 answers were calculated a second time in pandas, separately from the SQL. All 12 matched.
- The report and the dashboard read the same data, and the whole project was rebuilt from the public repo to confirm it
  gives the same results.

**Where AI was wrong**
1. **Orders per store.** Its first guess was about 4 orders per store each night, which would make the store cost more than
   ₹500 an order. The cleaned data shows about 33 orders, or roughly ₹70 each. Trusting the guess would have made nights
   look far worse than they are.
2. **City names.** Its first clean-up missed names with a space at the end, like `"bengaluru "`. A check comparing each
   order's city with its store's city found 19,772 rows that didn't match. After the fix it found 0.
3. **Day orders.** To test whether night orders lead to more day orders, it first divided by a number that had barely
   changed, so the answer was meaningless (anywhere from −106 to +82). It now uses night orders per customer, which the
   experiment did change.

**What I take from this:** the mistakes looked reasonable when you read them. Simple checks against the data caught them.

## Appendix: the 12 queries

These run on the cleaned tables built by `python build.py`. `int_orders` has one row per real order, in IST, with any
refund attached. Definitions follow `sql/04_questions/questions.md` from the dataset (v1.1).

```sql
-- Q1. Delivered orders after cleaning, all 16 weeks.
select count(*) as delivered_orders
from stg_orders
where status = 'DELIVERED';
```

```sql
-- Q2. Net GMV (GMV minus refunds) by city since launch, ranked.
select
  rank() over (order by sum(gmv - refund_amount) desc) as city_rank,
  city,
  round(sum(gmv), 0)                                   as gmv,
  round(sum(refund_amount), 0)                         as refunds,
  round(sum(gmv - refund_amount), 0)                   as net_gmv
from int_orders
where status = 'DELIVERED' and is_post_launch
group by city
order by city_rank;
```

```sql
-- Q3. Night share of delivered orders since launch.
select
  count(*) filter (where is_night)                               as night_orders,
  count(*)                                                       as all_orders,
  round(100.0 * count(*) filter (where is_night) / count(*), 2)  as night_share_pct
from int_orders
where status = 'DELIVERED' and is_post_launch;
```

```sql
-- Q4. Average order value (GMV) of night and day orders since launch.
select
  case when is_night then 'night' else 'day' end as period,
  count(*)                                       as orders,
  round(avg(gmv), 2)                             as aov
from int_orders
where status = 'DELIVERED' and is_post_launch
group by is_night
order by is_night desc;
```

```sql
-- Q5. On-time %: delivered within the promised minutes, since launch.
select
  case when is_night then 'night' else 'day' end                                     as period,
  count(*)                                                                           as orders,
  round(100.0 * count(*) filter (where delivered_minutes <= promised_minutes) / count(*), 2) as on_time_pct
from int_orders
where status = 'DELIVERED' and is_post_launch
group by is_night
order by is_night desc;
```

```sql
-- Q6. Contribution margin per order, night and day, since launch.
-- Night store cost covers all store-nights, including any with no orders.
with orders as (
  select o.city, o.is_night,
         p.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee as net_revenue,  -- cost_sheet.json definition
         p.gross_margin_on_goods * o.refund_amount                       as refund_margin,
         rc.rider_cost_per_order                                         as rider_cost,
         p.packaging_cost_per_order                                      as packaging_cost
  from int_orders o
  join raw_rider_cost rc on rc.hour = o.hour_ist
  cross join params p
  where o.status = 'DELIVERED' and o.is_post_launch
), store_nights as (  -- every open store-night, with or without orders
  select city, sum(store_cost) as store_cost from fct_store_night group by city
), cost as (select sum(store_cost) as night_store_cost from store_nights)
select
  case when is_night then 'night' else 'day' end                                   as period,
  count(*)                                                                         as orders,
  round(avg(net_revenue), 2)                                                       as net_revenue,
  round(avg(rider_cost), 2)                                                        as rider_cost,
  round(avg(packaging_cost), 2)                                                    as packaging,
  case when is_night then any_value(night_store_cost) else 0 end / count(*)        as store_cost_raw,
  round(store_cost_raw, 2)                                                         as store_cost,
  round(avg(net_revenue - rider_cost - packaging_cost) - store_cost_raw, 2)        as margin_per_order,
  round(avg(net_revenue - rider_cost - packaging_cost - refund_margin) - store_cost_raw, 2) as margin_after_refunds
from orders cross join cost
group by is_night
order by is_night desc;
```

```sql
-- Q7. Contribution margin per night order by city since launch, worst first.
with orders as (
  select o.city, o.is_night,
         p.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee as net_revenue,  -- cost_sheet.json definition
         p.gross_margin_on_goods * o.refund_amount                       as refund_margin,
         rc.rider_cost_per_order                                         as rider_cost,
         p.packaging_cost_per_order                                      as packaging_cost
  from int_orders o
  join raw_rider_cost rc on rc.hour = o.hour_ist
  cross join params p
  where o.status = 'DELIVERED' and o.is_post_launch
), store_nights as (  -- every open store-night, with or without orders
  select city, sum(store_cost) as store_cost from fct_store_night group by city
)
select
  o.city,
  count(*)                                                                            as night_orders,
  round(any_value(s.store_cost) / count(*), 2)                                        as store_cost_per_order,
  round(avg(net_revenue - rider_cost - packaging_cost) - any_value(s.store_cost) / count(*), 2) as margin_per_order,
  round(avg(net_revenue - rider_cost - packaging_cost - refund_margin) - any_value(s.store_cost) / count(*), 2)                                    as margin_after_refunds
from orders o
join store_nights s using (city)
where o.is_night
group by o.city
order by margin_per_order;
```

```sql
-- Q8. Of customers with at least one delivered night order since launch, the % with two or more.
with per_customer as (
  select customer_id, count(*) as night_orders
  from int_orders
  where status = 'DELIVERED' and is_post_launch and is_night
  group by customer_id
)
select
  count(*)                                                                as night_customers,
  count(*) filter (where night_orders >= 2)                               as repeat_customers,
  round(100.0 * count(*) filter (where night_orders >= 2) / count(*), 2)  as night_repeat_rate_pct
from per_customer;
```

```sql
-- Q9. Refunded GMV as % of GMV since launch. Each refund belongs to the period of its original order.
select
  case when is_night then 'night' else 'day' end       as period,
  round(sum(gmv), 0)                                   as gmv,
  round(sum(refund_amount), 0)                         as refunded_gmv,
  round(100.0 * sum(refund_amount) / sum(gmv), 2)      as refund_rate_pct
from int_orders
where status = 'DELIVERED' and is_post_launch
group by is_night
order by is_night desc;
```

```sql
-- Q10. Repeated order_id rows removed (test rows had already been taken out).
select
  count(*) filter (where not is_test and not is_refund_row)
    - count(distinct order_id) filter (where not is_test and not is_refund_row)  as order_duplicates,
  count(*) filter (where not is_test and is_refund_row)
    - count(distinct order_id) filter (where not is_test and is_refund_row)      as refund_duplicates,
  count(*) - count(distinct order_id)                                            as duplicates_in_raw_file,
  order_duplicates + refund_duplicates                                           as duplicates_removed
from stg_orders_typed;
```

```sql
-- Q11. Raw rows stamped in UTC (the legacy_pos system, format 2026-08-03T10:00:00Z).
select
  count(*)                                                  as raw_rows,
  count(*) filter (where created_at like '%Z')              as ends_in_z,
  count(*) filter (where source_system = 'legacy_pos')      as utc_rows
from raw_orders;
```

```sql
-- Q12. Delivered night orders per ASSIGNED user since launch, and the lift.
with per_group as (
  select e.experiment_group,
         count(distinct e.customer_id) as assigned_users,
         count(o.order_id)             as night_orders
  from stg_experiment e
  left join int_orders o
    on o.customer_id = e.customer_id and o.status = 'DELIVERED' and o.is_post_launch and o.is_night
  group by e.experiment_group
)
select
  experiment_group, assigned_users, night_orders,
  round(night_orders / assigned_users, 4) as night_orders_per_user,
  round(100.0 * ((night_orders / assigned_users)
        / max(case when experiment_group = 'control' then night_orders / assigned_users end) over () - 1), 2) as lift_pct
from per_group
order by experiment_group;
```
