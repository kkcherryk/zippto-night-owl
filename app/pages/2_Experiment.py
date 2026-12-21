import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from lib import setup, OUT

setup("Free delivery experiment", "🧪")
st.caption("Customers were randomised on 28 Sep: half get ₹0 delivery at night (control pays ₹25). "
           "Intent-to-treat over the 8 post-launch weeks, all 42,000 assigned customers, including those who never ordered. "
           "This page shows the fixed readout, so the sidebar filters do not apply here.")
eff = pd.read_csv(OUT / "experiment_effects.csv")
bal = pd.read_csv(OUT / "experiment_balance.csv")
wk = pd.read_csv(OUT / "experiment_weekly.csv")
het = pd.read_csv(OUT / "experiment_heterogeneity.csv")

prim = eff[eff.primary == True].iloc[0]
c = st.columns(4)
night = eff[eff.metric == "Night orders per user"].iloc[0]
conv = eff[eff.metric.str.startswith("Night conversion")].iloc[0]
c[0].metric("Night orders per user", f"{night.rel_lift:+.1%}", f"p={night.p:.3g}")
c[1].metric("Night conversion", f"{conv['diff'] * 100:+.2f} pts", f"p={conv.p:.2f} (not significant)", delta_color="off")
c[2].metric("Total contribution per user", f"−₹{abs(prim['diff']):.2f}", f"95% CI −₹{abs(prim.ci_low):.1f} to −₹{abs(prim.ci_high):.1f}",
            delta_color="inverse")
sp = lambda x: "0%" if round(abs(x) * 100) == 0 else f"{x:+.0%}"
c[3].metric("Lift week 1 → week 8", f"{sp(wk.rel_lift.iloc[0])} → {sp(wk.rel_lift.iloc[-1])}", "novelty effect", delta_color="off")

st.subheader("1. Is the randomisation sound?")
st.dataframe(bal[["check", "control", "treatment", "diff", "p"]].style.format(
    {"control": "{:,.2f}", "treatment": "{:,.2f}", "diff": "{:+,.2f}", "p": "{:.3f}"}, na_rep="–"), hide_index=True,
    use_container_width=True)
st.caption("Sample ratio, city mix and all pre-launch behaviour are balanced. Tenure differs by ~3 days (p≈0.01): "
           "tiny, and one of six checks, so likely chance. CUPED adjusts for pre-launch behaviour anyway.")

st.subheader("2. Effects (free delivery − control)")
show = eff[["metric", "control", "treatment", "diff", "rel_lift", "ci_low", "ci_high", "p", "cuped_ci_low", "cuped_ci_high"]]
st.dataframe(show.style.format({"control": "{:,.3f}", "treatment": "{:,.3f}", "diff": "{:+,.3f}", "rel_lift": "{:+.1%}",
                                "ci_low": "{:+,.3f}", "ci_high": "{:+,.3f}", "p": "{:.4f}", "cuped_ci_low": "{:+,.3f}",
                                "cuped_ci_high": "{:+,.3f}"}, na_rep="–"), hide_index=True, use_container_width=True)
st.caption("CI = Welch 95% interval; CUPED = same, adjusted with each customer's pre-launch value. Night AOV and the "
           "guardrails are per order (conditional on ordering), so read them as descriptive.")

st.subheader("3. Novelty: does the effect fade?")
fig = go.Figure()
fig.add_trace(go.Scatter(x=wk.week, y=wk["diff"], mode="lines+markers", name="Extra night orders / user",
                         error_y=dict(type="data", symmetric=False, array=wk.ci_high - wk["diff"], arrayminus=wk["diff"] - wk.ci_low)))
fig.add_hline(y=0, line_color="grey")
fig.update_layout(xaxis_title="Week since launch", yaxis_title="Treatment − control, night orders per user per week")
st.plotly_chart(fig, use_container_width=True)

st.subheader("4. By city and tenure")
st.dataframe(het[["city", "metric", "diff", "ci_low", "ci_high", "p", "rel_lift"]].style.format(
    {"diff": "{:+.3f}", "ci_low": "{:+.3f}", "ci_high": "{:+.3f}", "p": "{:.3f}", "rel_lift": "{:+.1%}"}),
    hide_index=True, use_container_width=True)
st.success("**Verdict:** free delivery makes existing night users order more often (+15%), but it doesn't bring in new night "
           "users, the lift fades to zero by week 8, and every order gives away ₹25. Net effect: **about ₹7.75 less "
           "contribution per customer over 8 weeks**. Recommend ending it.")
