import plotly.express as px
import streamlit as st
from lib import setup, filters, where, q, table, NIGHT, DAY

setup("Riders and delivery")
f = filters()
w, p = where(f)
h = q(f"""select hour_ist, count(*) orders, avg(case when on_time then 1.0 else 0 end) on_time,
                 avg(delivered_minutes) avg_minutes, avg(promised_minutes) promised
          from fct_order_margin where {w} group by 1 order by 1""", p)
l, r = st.columns(2)
l.plotly_chart(px.bar(h, x="hour_ist", y="on_time", title="On-time % by IST hour", labels={"hour_ist": "Hour", "on_time": ""}).update_yaxes(
    tickformat=".0%"), width="stretch")
r.plotly_chart(px.line(h.rename(columns={"avg_minutes": "Actual", "promised": "Promised"}), x="hour_ist", y=["Actual", "Promised"], markers=True, title="Delivery minutes vs promise",
                       labels={"hour_ist": "Hour", "value": "Minutes", "variable": ""}), width="stretch")
d = q(f"""select case when is_night then 'Night (promise 15)' else 'Day (promise 10)' end as part, delivered_minutes, count(*) n
          from fct_order_margin where {w} group by all""", p)
st.plotly_chart(px.bar(d, x="delivered_minutes", y="n", color="part", barmode="group", title="How long deliveries take",
                       color_discrete_map={"Night (promise 15)": NIGHT, "Day (promise 10)": DAY},
                       labels={"delivered_minutes": "Minutes", "n": "Orders", "part": ""}),
                width="stretch")
rid = q(f"""select rider_id, city, count(*) orders, avg(case when on_time then 1.0 else 0 end) on_time,
                   count(*) filter (where is_night) night_orders
            from fct_order_margin where {w} group by all order by on_time asc limit 20""", p)
st.subheader("Riders with the lowest on-time % in this filter")
table(rid.style.format({"on_time": "{:.1%}"}))
