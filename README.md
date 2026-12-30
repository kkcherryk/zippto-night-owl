# 🌙 Zippto Night Owl: are late-night orders making or losing money?

India AI Open · Round 2 · Data Analyst (Gen AI) · Build

![SQL](https://img.shields.io/badge/SQL-0D1117?style=flat-square&logo=duckdb&logoColor=22D3EE) ![DuckDB](https://img.shields.io/badge/DuckDB-0D1117?style=flat-square&logo=duckdb&logoColor=22D3EE) ![pandas](https://img.shields.io/badge/pandas-0D1117?style=flat-square&logo=pandas&logoColor=22D3EE) ![statsmodels](https://img.shields.io/badge/statsmodels-0D1117?style=flat-square&logo=python&logoColor=22D3EE) ![Streamlit](https://img.shields.io/badge/Streamlit-0D1117?style=flat-square&logo=streamlit&logoColor=22D3EE) ![Plotly](https://img.shields.io/badge/Plotly-0D1117?style=flat-square&logo=plotly&logoColor=22D3EE) [![CI](https://github.com/kkcherryk/zippto-night-owl/actions/workflows/ci.yml/badge.svg)](https://github.com/kkcherryk/zippto-night-owl/actions/workflows/ci.yml)

**Answer in one line:** night delivery loses about **₹24 per order** once the ₹2,300-a-night store is paid for. Free
delivery adds orders but loses money, and its boost fades to zero by week 8. **Recommendation:** end free delivery, close
nights in Gurugram and Hyderabad, and keep Bengaluru and Mumbai at ₹25 for one more test.

| | |
|---|---|
| 📊 Live dashboard | [zippto-night-owl-kk.streamlit.app/dashboard](https://zippto-night-owl-kk.streamlit.app/dashboard) |
| 🌙 Website | [zippto-night-owl-kk.streamlit.app](https://zippto-night-owl-kk.streamlit.app) |
| 📄 Report (with CFO memo) | [`report/report.pdf`](report/report.pdf) · [`report/report.md`](report/report.md) |
| 🧾 CFO memo only | [`report/cfo_memo.md`](report/cfo_memo.md) |

## What's inside
```
build.py               raw CSVs → DuckDB, every SQL file in order → app/data/*.parquet
sql/01_staging         types, IST time zone, city map, de-duplication, test orders, refunds split off
sql/02_intermediate    parameters from the cost sheet, enriched orders (hour band, week, night, group)
sql/03_marts           margin per order, store-nights, per-customer experiment table, summaries
sql/04_questions       the 12 business questions (qNN.sql + questions.json)
sql/99_checks          data-quality issue log and integrity checks (M1)
analysis/              unit economics, experiment (+ CUPED, novelty, halo IV), forecast, questions
app/                   Streamlit dashboard: 9 pages incl. scenario simulator and "Ask the data"
report/                template.md → report.md / .html / .pdf (numbers filled in from outputs/)
tests/                 data tests + every dashboard page renders
docs/                  metric definitions, data dictionary, assumptions
AI_LOG.md              where AI helped, how it was checked, where it was wrong (M7)
```

## Run it
```bash
pip install -r requirements.txt
python build.py                 # ~10 s: rebuilds zippto.duckdb and the dashboard data
python analysis/run_all.py      # analysis + report (PDF needs Microsoft Edge on Windows)
pytest tests                    # reconciliation, margin identity, 12 answers, report = database, pages render
streamlit run app/Home.py       # dashboard on http://localhost:8501
```
"Ask the data" uses Claude if `ANTHROPIC_API_KEY` is set (env var or `.streamlit/secrets.toml`, never committed). Without a key
it runs in demo mode.

## Method in brief
- **Cleaning (M1):** 6 planted issues found, each with before/after counts. Fix order matters: time zone and city first,
  then de-duplicate. Refunds are booked to the original order's hour.
- **Margin (M2):** 22% × (GMV − discount − refund) + fee − rider (by IST hour) − ₹7 packaging − night store share.
- **Experiment (M4):** intent-to-treat on all 42,000 customers. Checks for sample ratio and balance; Welch, bootstrap and
  CUPED CIs; weekly novelty check; city and tenure splits; "could this be wrong?" section.
- **Bonus:** day-order halo via the experiment (instrumental variable), a 4-week ETS forecast backtested against
  seasonal-naive and SARIMA, a text-to-SQL chat with guardrails, and a scenario simulator.
