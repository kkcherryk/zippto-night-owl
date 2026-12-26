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
