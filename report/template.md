# Zippto Night Owl: are late-night orders making or losing money?

**India AI Open · Round 2 · Data Analyst (Gen AI) · Build**
Data: {raw_rows} raw order rows, 3 Aug – 22 Nov 2026 (16 weeks). Night = 00:00–04:00 IST, launched 28 Sep in 4 cities.
Live dashboard: [zippto-night-owl-kk.streamlit.app/dashboard](https://zippto-night-owl-kk.streamlit.app/dashboard) · Repository: [kkcherryk/zippto-night-owl](https://github.com/kkcherryk/zippto-night-owl) · Rebuild everything: `python build.py && python analysis/run_all.py`

<!-- MEMO START -->

## CFO memo

**To:** CFO · **Re:** Should Zippto keep late-night delivery? · **Data:** 8 weeks since launch, 42,000 customers

**Decision: don't scale night delivery and don't kill it everywhere. End free delivery now, close nights in Gurugram
and Hyderabad, and keep Bengaluru and Mumbai at a ₹25 fee for one more 12-week test.**

**Evidence**

1. **Night orders lose money once the night store is paid for.** A night order earns {night_pre} before the
   ₹2,300-a-night store cost and {night_cm} after it (a day order earns {day_cm}). Night delivery lost
   **{night_loss}** in 8 weeks (≈ {night_loss_year} a year). A store needs about **{be_ctrl} orders a night** to break even at
   a ₹25 fee. Bengaluru ({blr_on}) and Mumbai ({mum_on}) are close; Gurugram ({gur_on}) and Hyderabad ({hyd_on}) are
   nowhere near, and account for **{gh_loss}** of the loss.
2. **Free delivery loses money and its effect is fading.** In the randomised test it raised night orders per customer
   by {night_lift}, but it did **not** create new night customers ({conv_diff}, p = {conv_p}). The lift fell from
   {w1} in week 1 to {w8} in week 8. Net effect: **{prim} contribution per customer** over 8 weeks (95% CI {prim_lo} to
   {prim_hi}, p = {prim_p}), about **{fd_impact}** across the free-delivery half.
3. **There's no sign yet of the "habit" Growth expects.** Customers pushed into more night orders did not order more in
   the day: {day_itt} day orders per customer (95% CI {day_itt_lo} to {day_itt_hi}, p = {day_itt_p}). Day volume per week
   was flat before and after launch ({day_pre} vs {day_post}).

**What it's worth:** Bengaluru + Mumbai with a ₹25 fee for everyone is about break-even ({rd4} per 8 weeks). Closing at
2 AM instead of 4 AM could make it **{rd2p}**, but only if the ₹2,300 store cost scales with hours open; if it's a
fixed nightly cost, closing early makes things worse ({rd2f}).

**Risks / what would change my mind**
- 8 weeks is short for habits. A 12-week city holdout would measure long-run day spillover properly.
- The store-cost structure (hourly vs fixed) decides the closing-hour call. Needs confirming with Finance.
- Closing two cities may cost some brand goodwill. Our data can't measure that.

**Next step:** switch off free delivery and Gurugram/Hyderabad nights from 1 Jan; review Bengaluru/Mumbai store-nights
weekly against the break-even line of {be_ctrl} orders.

<!-- MEMO END -->

---

## 1. Data quality (M1)

All counts below are computed by `sql/99_checks/01_dq_issue_log.sql`; nothing was typed by hand.

{dq_table}

**From {raw_rows} raw rows to {clean_orders} real orders, of which {delivered} were delivered and used for margin.**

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

{ic_table}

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

{band_table}

**Night, by city:**

{city_table}

**Night, by experiment group:**

{grp_table}

**Are night orders margin-positive? No.** Night orders earn {night_pre} before the store cost, roughly half a day order,
because baskets are smaller ({night_aov} vs {day_aov}) and riders cost ₹58 instead of ₹34. The night store then costs
{night_store} per order at today's volume of {orders_sn} orders per store-night.

- Break-even is ₹2,300 ÷ margin before store cost: **{be_ctrl} orders per store-night at the ₹25 fee** ({ctrl_pre} per order),
  and **{be_free}** with free delivery ({free_pre} per order).
- Within the night, demand falls fast: {h0} orders per store in the 00:00 hour vs {h3} in the 03:00 hour.

**Closing-hour scenarios (all cities, current pricing):**

{sc_table}

**Redesign: Bengaluru and Mumbai only, ₹25 fee for everyone** (volume from the control group, scaled to all customers):

{rd_table}

## 3. The 12 business questions (M3)

Delivered orders only, using the definitions in the dataset's `questions.md`. The full queries are in the appendix.

**Why question 6 differs from section 2.** Question 6 uses the cost sheet formula exactly as written, which ignores refunds.
Section 2 and the memo also take off the margin lost on refunded goods, so their night figure is about ₹3 lower. The
conclusion is the same either way: night orders lose money.

{questions}

## 4. Experiment readout: free delivery vs control (M4)

**Design.** Customers were randomised on 28 Sep (free delivery {n_t}, control {n_c}). Free-delivery customers pay ₹0 at
night; control pays ₹25; everyone pays ₹15 in the day. Analysis is intent-to-treat over the 8 post-launch weeks, with
every assigned customer included (customers who never ordered count as zero). The primary metric, chosen before looking
at results, is **total contribution per customer before store cost**. Store cost is excluded because it is fixed per
store-night and doesn't change with group.

**4.1 Is the randomisation sound?**

{bal_table}

The split matches 50/50 (p = {srm_p}), cities are balanced (p = {city_p}), and pre-launch behaviour is the same
(pre-period orders p = {pre_p}). Tenure differs by about 3 days. That's tiny and one of six checks, so likely chance,
and CUPED adjusts for pre-launch behaviour anyway. Compliance: {compliance} of free-delivery night orders were charged ₹0.

**4.2 Effects**

{eff_table}

Methods: Welch t-test with 95% CI for means; two-proportion z-test for rates; 1,000-sample bootstrap CIs agree (see
`outputs/experiment_effects.csv`). **CUPED** uses each customer's pre-launch value to cut noise (up to ~40% variance
reduction on day metrics; none on night metrics, because nobody had night orders before launch). The minimum detectable
effect on the primary metric is about {mde} per customer.

**Reading it:**
- Free delivery made existing night customers order more often ({night_lift}, p {night_lift_p}). It did not bring in new
  night customers (conversion {conv_diff}, p = {conv_p}).
- Basket size, on-time %, refunds and cancellations didn't change.
- Each extra order gave away ₹25 of fee, so night contribution per customer fell, and total contribution fell by
  **{prim} per customer** (CI {prim_lo} to {prim_hi}). That's **{fd_impact} over 8 weeks** (≈ {fd_impact_year} a year).

**4.3 Novelty effect**

![Weekly effect](charts/experiment_weekly.png)

{wk_table}

The lift falls by about {slope} percentage points a week (p = {slope_p}). Per customer, the extra night orders went from
{l12} in weeks 1–2 to {l78} in weeks 7–8 (difference p {decline_p}). By week 8 the effect is gone. The 8-week
average therefore **overstates** the long-run benefit.

**4.4 By city and tenure**

{het_table}

Every city shows more night orders. The margin damage is largest in Hyderabad. Newer customers (under 90 days) didn't
respond at all.

**4.5 Could this result be wrong?**
- **Novelty in reverse.** If the habit takes longer than 8 weeks to form, a longer test could look better. We can't rule
  this out; the trend in 4.3 points the other way.
- **Spillover.** Treatment and control customers share riders and stores. If free-delivery orders slowed control
  deliveries, control looks worse. On-time % is equal across groups, so this is unlikely to be large.
- **Multiple metrics.** We report 12 metrics. The primary metric was named first and is significant on its own
  (p = {prim_p}). Several secondary results would not survive a strict correction, and we don't lean on them.
- **AOV is conditional.** It only covers customers who ordered, so it isn't a randomised comparison. It's shown for
  description only.
- **Cost assumptions.** The rider cost per order is the same whoever pays the fee. If riders are paid per shift, extra
  orders are cheaper than assumed and the loss is smaller.
- **Seasonality.** Diwali falls inside the window. It affects both groups equally, so the comparison holds, but absolute
  levels may not repeat.

## 5. Bonus

### 5.1 Do night customers order more in the day too? (habit / halo)

Comparing night customers to everyone else is biased: heavy customers choose night delivery. A naive
difference-in-differences inside the control group gives {did} day orders per customer, with a pre-launch gap already
present. So we use the experiment instead:
- Free delivery randomly pushed some customers into more night orders, so its effect on **day** orders is causal:
  **{day_itt}** day orders per customer (CUPED 95% CI {day_itt_lo} to {day_itt_hi}, p = {day_itt_p}). Not significant.
- **Instrumental-variable estimate:** each extra night order brought {iv} extra day orders (95% CI {iv_lo} to {iv_hi}),
  worth {iv_rs} of day margin (CI {iv_rs_lo} to {iv_rs_hi}).
- The point estimate is positive but the interval includes zero. A habit benefit can't be ruled out, but it isn't shown
  either, and it would need to be at the top of that range to pay for the night loss.

### 5.2 Four-week night demand forecast

![Forecast](charts/forecast.png)

{fb_table}

{fw_table}

The chosen model is **{fc_model}** (holdout MAPE {fc_mape}). Night demand drifted down from {first4} to {last4} orders a day
between the first and second four weeks. About **{fc_week} night orders a week** are expected, or **{fc_per_sn} per
store-night**, which stays below the {be_ctrl}-order break-even. Weekly ranges are the sum of daily 95% bounds, so they're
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

1. **End free delivery.** It saves about {fd_save} per 8 weeks, with no measurable loss of night customers.
2. **Close night delivery in Gurugram and Hyderabad.** About 23 orders a night against a break-even near 39; each store
   loses about {gh_per_night} a night.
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
- The margin formula was worked through on one real refunded night order, then tested on all {delivered} orders.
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

{question_sql}
