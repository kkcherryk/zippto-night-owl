# AI log (M7)

I used an AI assistant (Claude) throughout this project. This table lists the main jobs it did, how each one was checked, and what happened, including the mistakes.

| Date | Task | What AI produced | How it was checked | Outcome |
|---|---|---|---|---|
| 21 Dec | First look at the data | Profiling: row counts, city spellings, two timestamp formats, refund rows, test orders | Re-ran counts in SQL (`99_checks`) | Kept |
| 21 Dec | Estimate of night store cost per order | Said "≈4 orders per store-night" → ₹500+/order | Recomputed from cleaned data: ≈33 orders, ₹70/order | **AI was wrong**, corrected |
| 21 Dec | City cleaning SQL | 13-value mapping | Integrity check "order city ≠ store city" returned 19,772 instead of 0 | **AI missed trailing spaces**, fixed with `trim()` |
| 21 Dec | Refund attribution | Spotted refunds are stamped exactly 6 h after the order | Checked lag distribution: min = max = 6 h | Kept; refunds booked to the original hour |
| 21 Dec | Margin SQL | Waterfall formula | Identity test over all delivered orders + one order by hand | Kept |
| 21 Dec | Halo / IV estimate | Divided day-order effect by effect on night *conversion* | CI came out −106 to +82; conversion effect not significant → weak instrument | **AI was wrong**, switched to night *orders* |
| 21 Dec | Dashboard, tests, report generator | Streamlit pages, pytest, template | All pages render in tests; report numbers generated from outputs | Kept |
| 26 Dec | The 12 business questions | One SQL query for each question | Calculated again in pandas, separately from the SQL | All 12 matched |
| 26 Dec | Report wording | Wrote that AI had not been used to choose the main metric or the recommendation | Compared with the project history | **AI was wrong**: it had suggested both, so the report was corrected |
| 26 Dec | Repeatable results | One range changed slightly each time the project was rebuilt | Rebuilt twice and compared the two reports | Fixed by reading the rows in a set order |
| 26 Dec | Website and dashboard design | 3D city, page design, filters and the move to one Streamlit link | Automated tests, plus opening every live page | Kept |
