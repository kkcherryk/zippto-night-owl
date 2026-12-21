import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from lib import setup, filters, where, q, rs

setup("Unit economics", "💰")
f = filters()
w, p = where(f)
st.caption("Contribution margin per delivered order = 22% x (GMV - discount - refund) + delivery fee "
           "- rider cost (by IST hour) - ₹7 packaging - night store cost share (₹2,300 per store-night ÷ that night's orders).")

m = q(f"""select avg(gmv) gmv, avg(discount) discount, avg(refund_amount) refund, avg(goods_margin) goods,
                 avg(delivery_fee) fee, avg(rider_cost) rider, avg(packaging_cost) pack, avg(store_cost_share) store,
                 avg(contribution_margin) cm, count(*) n
          from fct_order_margin where {w}""", p).iloc[0]
fig = go.Figure(go.Waterfall(
    x=["Goods margin (22%)", "Delivery fee", "Rider", "Packaging", "Night store", "Contribution"],
    measure=["relative", "relative", "relative", "relative", "relative", "total"],
    y=[m.goods, m.fee, -m.rider, -m.pack, -m.store, 0],
    text=[f"{v:+.1f}" for v in [m.goods, m.fee, -m.rider, -m.pack, -m.store, m.cm]], textposition="outside",
    decreasing={"marker": {"color": "#dc2626"}}, increasing={"marker": {"color": "#16a34a"}},
    totals={"marker": {"color": "#2563eb"}}))
fig.update_layout(title=f"Average order in your filter ({m.n:,.0f} orders, AOV {rs(m.gmv)})", yaxis_title="₹ per order")
st.plotly_chart(fig, use_container_width=True)

st.subheader("Margin per order: hour band x city")
hc = q(f"""select hour_band, city, avg(contribution_margin) margin_per_order, count(*) orders
           from fct_order_margin where {w} group by all""", p)
fig = px.density_heatmap(hc, x="city", y="hour_band", z="margin_per_order", histfunc="avg", text_auto=".1f",
                         color_continuous_scale="RdYlGn", color_continuous_midpoint=0)
fig.update_layout(yaxis={"categoryorder": "category descending"})
st.plotly_chart(fig, use_container_width=True)

st.subheader("Night orders by experiment group")
ng = q(f"""select experiment_group, city, count(*) orders, avg(gmv) aov, avg(delivery_fee) fee,
                  avg(contribution_pre_store) before_store_cost, avg(store_cost_share) store_cost, avg(contribution_margin) margin
           from fct_order_margin where {w} and is_night group by grouping sets ((experiment_group), (experiment_group, city))
           order by 1, 2 nulls first""", p)
ng["city"] = ng.city.fillna("All cities")
st.dataframe(ng.style.format({"orders": "{:,.0f}", "aov": "₹{:.0f}", "fee": "₹{:.1f}", "before_store_cost": "₹{:.1f}",
                              "store_cost": "₹{:.1f}", "margin": "₹{:.1f}"}), hide_index=True, use_container_width=True)
st.markdown("""
**How to read this**
- A night order earns about **₹46** before the store cost (₹59 when the customer pays the ₹25 fee, ₹34 with free delivery).
  The night store costs ₹2,300 a night, and each store gets about 33 orders, so about **₹70 per order**.
- **Break-even:** ₹2,300 ÷ ₹59 ≈ **39 orders per store-night** with the fee, ≈ **67** with free delivery.
- Bengaluru (45/night) and Mumbai (40/night) are close. Gurugram and Hyderabad (about 23/night) lose about ₹1,250 every night per store.
""")
