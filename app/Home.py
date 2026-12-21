import plotly.express as px
import streamlit as st
from lib import setup, filters, where, q, kpis, rs, pct, hero

setup("Are late-night orders making or losing money?")
hero("The answer",
     "Night delivery loses <b>₹24 per order</b> after the night store is paid for. Free delivery makes it worse "
     "and its boost fades by week 8.",
     "Recommendation: end free delivery, close nights in Gurugram and Hyderabad, keep Bengaluru and Mumbai at ₹25 "
     "and re-test. Details on each page →")
st.caption("Night = 00:00-04:00 IST, launched 28 Sep 2026. Data: 3 Aug - 22 Nov 2026, cleaned (see Data quality). "
           "Sidebar filters apply to every page except the fixed experiment readout and forecast.")
f = filters()
k = kpis(f)
c = st.columns(3)
c[0].metric("Orders", f"{k.orders:,.0f}")
c[1].metric("GMV", rs(k.gmv))
c[2].metric("AOV", rs(k.aov))
c = st.columns(3)
c[0].metric("Margin / order", rs(k.margin_per_order, 1))
c[1].metric("Repeat rate", pct(k.repeat_rate), help="Share of ordering customers (in the filter) with 2+ orders")
c[2].metric("On-time %", pct(k.on_time), help="Delivered within promised minutes (10 day / 15 night)")

w, p = where(f)
wk = q(f"""select week_no, week_start, case when is_night then 'Night' else 'Day' end as part,
                  count(*) orders, sum(gmv) gmv, avg(contribution_margin) margin_per_order, sum(contribution_margin) margin
           from fct_order_margin where {w} group by all order by 1""", p)
l, r = st.columns(2)
fig = px.bar(wk, x="week_no", y="orders", color="part", title="Orders per week",
             color_discrete_map={"Day": "#94a3b8", "Night": "#1e3a8a"}, labels={"week_no": "Week", "orders": "Orders", "part": ""})
fig.add_vline(x=8.5, line_dash="dash", line_color="red", annotation_text="Night launch")
l.plotly_chart(fig, use_container_width=True)
fig = px.line(wk, x="week_no", y="margin_per_order", color="part", markers=True, title="Margin per order (₹)",
              color_discrete_map={"Day": "#94a3b8", "Night": "#1e3a8a"},
              labels={"week_no": "Week", "margin_per_order": "₹ per order", "part": ""})
fig.add_hline(y=0, line_color="grey")
r.plotly_chart(fig, use_container_width=True)

st.subheader("By hour band")
hb = q(f"""select hour_band, count(*) orders, sum(gmv) gmv, avg(gmv) aov, avg(contribution_margin) margin_per_order,
                  sum(contribution_margin) total_margin, avg(case when on_time then 1.0 else 0 end) on_time
           from fct_order_margin where {w} group by 1 order by 1""", p)
st.dataframe(hb.style.format({"orders": "{:,.0f}", "gmv": "₹{:,.0f}", "aov": "₹{:,.0f}", "margin_per_order": "₹{:,.1f}",
                              "total_margin": "₹{:,.0f}", "on_time": "{:.1%}"}), use_container_width=True, hide_index=True)
st.caption("**Headline:** day orders earn about ₹95 each. Night orders earn about ₹46 before the night store cost and "
        "lose about ₹24 after it (₹11 for users paying the ₹25 fee, ₹36 for free-delivery users). See Unit economics and Experiment.")
