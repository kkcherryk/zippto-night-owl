# Submission notes (not graded; for you)

## "What you built, in 3 lines" (≤ 600 characters, the AI interview starts from this)
Draft. Rewrite it in your own words:

> A reproducible analysis showing Zippto's night delivery loses ~₹24/order once night store costs are paid, and that free delivery's +15% order lift fades to zero by week 8 while costing ₹7.75/customer.
> Built as layered DuckDB SQL → Python stats (CUPED, novelty, IV halo, ETS forecast) → a Streamlit dashboard with a break-even simulator and text-to-SQL chat; 23 tests keep report = data.
> Next: a 12-week city holdout testing fee, closing hour and long-run day spillover.

## Still to do (needs you)
1. **The 12 business questions:** paste them in, then fill in `sql/04_questions/questions.json` and add `qNN.sql`.
   `python analysis/run_all.py` puts them in the report.
2. **GitHub:** create a *new public* repo (after 21 Dec), push, and commit on several days.
3. **Streamlit Community Cloud:** sign in with GitHub, deploy `app/Home.py`, check it in an incognito window.
4. Put both links at the top of `report/template.md` and in `README.md`, then rerun the report.
5. **Rewrite `AI_LOG.md` and report section 7 in your own words.**
6. Optional: Google Doc copy of the report.

## Walkthrough prep: the three questions they said they'll ask
**A cleaning decision.** "Refunds are separate negative rows stamped exactly 6 h after the order. I booked each refund to
its original order, otherwise a 1 AM order's refund lands at 7 AM and night looks better than it is. I also fixed time
zones and city names *before* de-duplicating, because the duplicate pairs only differed in those fields."

**How margin was computed.** Walk through one order: 22% × (GMV − discount − refund) + fee − ₹58 rider − ₹7 packaging
− (₹2,300 ÷ that store's orders that night). Night: ₹46 before store cost, −₹24 after. Break-even = 2,300 ÷ 59 ≈ 39
orders a night at the ₹25 fee.

**Could the experiment be wrong?** Novelty (lift fell from +37% to 0), only 8 weeks for habits, many metrics (primary
named up front), AOV is conditional, rider-cost assumption, and Diwali in the window. Randomisation itself checks out.

## Other likely questions
- *Why not just say "close night delivery"?* Bengaluru and Mumbai are within ~10–20% of break-even. Closing at 2 AM may
  flip them to profit, but only if store cost is hourly. That's worth one cheap test.
- *Why CUPED?* It uses 8 weeks of pre-launch data per customer to cut noise (~30–40% on day metrics) without bias.
- *Why is the halo estimate an IV?* Night customers self-select. Free delivery randomly pushed night orders up, so it's a
  clean instrument for "more night orders → more day orders?".
