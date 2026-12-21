import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from lib import setup, OUT

setup("4-week night demand forecast", "📈")
act = pd.read_csv(OUT / "night_daily_actuals.csv", parse_dates=["d"])
fc = pd.read_csv(OUT / "forecast_4wk.csv", parse_dates=["date"])
bt = pd.read_csv(OUT / "forecast_backtest.csv")
series = st.selectbox("Series", ["Total", "Bengaluru", "Mumbai", "Gurugram", "Hyderabad"])
s = fc[fc.series == series]
fig = go.Figure()
fig.add_trace(go.Scatter(x=act.d, y=act[series], name="Actual", line=dict(color="#1e3a8a")))
fig.add_trace(go.Scatter(x=pd.concat([s.date, s.date[::-1]]), y=pd.concat([s.hi95, s.lo95[::-1]]), fill="toself",
                         fillcolor="rgba(234,88,12,0.15)", line=dict(width=0), name="95% interval"))
fig.add_trace(go.Scatter(x=pd.concat([s.date, s.date[::-1]]), y=pd.concat([s.hi80, s.lo80[::-1]]), fill="toself",
                         fillcolor="rgba(234,88,12,0.3)", line=dict(width=0), name="80% interval"))
fig.add_trace(go.Scatter(x=s.date, y=s.forecast, name=f"Forecast ({s.model.iloc[0]})", line=dict(color="#ea580c")))
fig.update_layout(yaxis_title="Night orders per day")
st.plotly_chart(fig, use_container_width=True)
st.subheader("Backtest on the last 14 days (lower MAPE is better)")
st.dataframe(bt[bt.series == series].style.format({"holdout_mape": "{:.1%}"}), hide_index=True, use_container_width=True)
st.caption(f"Forecast average: {s.forecast.mean():.0f} orders/day. With 16 night stores (4 per city), the total series is about "
           f"{fc[fc.series=='Total'].forecast.mean() / 16:.1f} orders per store-night vs a break-even of ~39 (₹25 fee).")
