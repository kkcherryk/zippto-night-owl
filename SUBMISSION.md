# Submission notes (not graded; for you)

## "What you built, in 3 lines" (≤ 600 characters, the AI interview starts from this)
> Night delivery at Zippto loses about ₹24 per order once the night store is paid for. Free delivery got people ordering 15% more at first, but that faded to nothing by week 8. My advice: end it, close nights in Gurugram and Hyderabad, and keep testing Bengaluru and Mumbai.
> I built it with AI help: SQL cleans 340,000 rows, Python tests the experiment, and a Streamlit dashboard shows the results.
> Next I'd run a 12-week test on the fee and closing time, and ask Finance whether the ₹2,300 store cost is per hour or per night.

## Still to do (needs you)
1. ~~The 12 business questions~~: answered 26 Dec, in the report and `outputs/questions_answers.md`.
2. ~~GitHub~~: public repo kkcherryk/zippto-night-owl.
3. ~~Streamlit~~: website at https://zippto-night-owl-kk.streamlit.app, dashboard at https://zippto-night-owl-kk.streamlit.app/dashboard.
4. ~~Links~~: in the report, README and website.
5. ~~`AI_LOG.md` and report section 7~~: written 26 Dec. Read both before the interview and change anything that isn't how you'd say it.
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
