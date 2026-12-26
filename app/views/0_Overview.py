import plotly.express as px
import streamlit as st
from lib import setup, filters, where, q, kpis, rs, pct, hero, table, DAY, NIGHT

setup("Are late-night orders making or losing money?")
hero("Night delivery loses <b>₹24 per order</b> once the night store is paid for.",
     "Free delivery makes the loss bigger, and the extra orders it brings fade away by week 8. Our advice: end free delivery, "
     "close nights in Gurugram and Hyderabad, and keep Bengaluru and Mumbai at a ₹25 fee for one more test.")
st.caption("Night = 00:00-04:00 IST, launched 28 Sep 2026. Data: 3 Aug - 22 Nov 2026, cleaned (see Data quality). "
           "Sidebar filters apply to every page except the fixed experiment readout and forecast.")
f = filters()
k = kpis(f)
w, p = where(f)
trend = q(f"""select week_no, count(*) orders, sum(gmv) gmv, avg(gmv) aov, avg(contribution_margin) margin, avg(case when on_time then 1.0 else 0 end) on_time
              from fct_order_margin where {w} group by 1 order by 1""", p)
again = q(f"""select week_no, avg(case when n > 1 then 1.0 else 0 end) again from
              (select week_no, customer_id, count(*) n from fct_order_margin where {w} group by all) group by 1 order by 1""", p).again
CARDS = [("Orders", f"{k.orders:,.0f}", trend.orders, "Delivered orders. The line shows each week."),
         ("Sales (GMV)", rs(k.gmv), trend.gmv, "Value of goods sold, before discounts and refunds."),
         ("Average order", rs(k.aov), trend.aov, "Average order value (AOV)."),
         ("Margin per order", rs(k.margin_per_order, 1), trend.margin, "What is left after the rider, packaging and night store are paid."),
         ("Customers who came back", pct(k.repeat_rate), again, "Repeat rate: customers with 2 or more orders in the chosen period. The line shows 2 or more within one week."),
         ("Delivered on time", pct(k.on_time), trend.on_time, "Within the promised minutes: 10 in the day, 15 at night.")]
for row in (CARDS[:3], CARDS[3:]):
    for col, (label, value, line, note) in zip(st.columns(3), row):
        col.metric(label, value, help=note, border=True, chart_data=line.round(4).tolist() if len(line) > 1 else None, chart_type="line", height="stretch")

wk = q(f"""select week_no, week_start, case when is_night then 'Night' else 'Day' end as part,
                  count(*) orders, sum(gmv) gmv, avg(contribution_margin) margin_per_order, sum(contribution_margin) margin
           from fct_order_margin where {w} group by all order by 1""", p)
l, r = st.columns(2)
fig = px.bar(wk, x="week_no", y="orders", color="part", title="Orders per week",
             color_discrete_map={"Day": DAY, "Night": NIGHT}, labels={"week_no": "Week", "orders": "Orders", "part": ""})
fig.add_vline(x=8.5, line_dash="dash", line_color="#f6f2ee", annotation_text="Night launch")
l.plotly_chart(fig, width="stretch")
fig = px.line(wk, x="week_no", y="margin_per_order", color="part", markers=True, title="Margin per order (₹)",
              color_discrete_map={"Day": DAY, "Night": NIGHT},
              labels={"week_no": "Week", "margin_per_order": "₹ per order", "part": ""})
fig.add_hline(y=0, line_color="grey")
r.plotly_chart(fig, width="stretch")

st.subheader("By hour band")
hb = q(f"""select hour_band, count(*) orders, sum(gmv) gmv, avg(gmv) aov, avg(contribution_margin) margin_per_order,
                  sum(contribution_margin) total_margin, avg(case when on_time then 1.0 else 0 end) on_time
           from fct_order_margin where {w} group by 1 order by 1""", p)
table(hb.style.format({"orders": "{:,.0f}", "gmv": "₹{:,.0f}", "aov": "₹{:,.0f}", "margin_per_order": "₹{:,.1f}",
                              "total_margin": "₹{:,.0f}", "on_time": "{:.1%}"}))
st.caption("**Headline:** day orders earn about ₹95 each. Night orders earn about ₹46 before the night store cost and "
        "lose about ₹24 after it (₹11 for users paying the ₹25 fee, ₹36 for free-delivery users). See Unit economics and Experiment.")
