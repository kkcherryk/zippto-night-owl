import plotly.express as px
import streamlit as st
from lib import setup, filters, where, q, rs, pct

setup("Cities and stores (drill-down)", "🏙️")
f = filters()
w, p = where(f)
st.caption("Drill down: city → store → store-night → orders.")

city = q(f"""select city, count(*) orders, sum(gmv) gmv, avg(gmv) aov, avg(contribution_margin) margin_per_order,
                    sum(contribution_margin) margin, avg(case when on_time then 1.0 else 0 end) on_time
             from fct_order_margin where {w} group by 1 order by margin desc""", p)
st.dataframe(city.style.format({"orders": "{:,.0f}", "gmv": "₹{:,.0f}", "aov": "₹{:.0f}", "margin_per_order": "₹{:.1f}",
                                "margin": "₹{:,.0f}", "on_time": "{:.1%}"}), hide_index=True, use_container_width=True)
sel_city = st.selectbox("1 · Pick a city", city.city.tolist())

stores = q(f"""select o.store_id, s.night_enabled, count(*) orders, avg(gmv) aov, avg(contribution_margin) margin_per_order,
                      sum(contribution_margin) margin, count(*) filter (where is_night) night_orders
               from fct_order_margin o join stg_stores s using (store_id)
               where {w.replace('city in', 'o.city in')} and o.city = ? group by all order by margin desc""", p + [sel_city])
st.dataframe(stores.style.format({"orders": "{:,.0f}", "aov": "₹{:.0f}", "margin_per_order": "₹{:.1f}", "margin": "₹{:,.0f}",
                                  "night_orders": "{:,.0f}"}), hide_index=True, use_container_width=True)
night_stores = stores[stores.night_enabled].store_id.tolist()
if not night_stores:
    st.info("No night-enabled stores in this filter.")
    st.stop()
sel_store = st.selectbox("2 · Pick a night store to see every night it was open", night_stores)

sn = q("select * from fct_store_night where store_id = ? order by night_date", [sel_store])
c = st.columns(4)
c[0].metric("Nights open", len(sn))
c[1].metric("Orders / night", f"{sn.orders.mean():.1f}")
c[2].metric("Profit / night", rs(sn.night_profit.mean()))
c[3].metric("Nights in profit", pct((sn.night_profit > 0).mean(), 0))
fig = px.bar(sn, x="night_date", y="night_profit", color=sn.night_profit > 0,
             color_discrete_map={True: "#16a34a", False: "#dc2626"}, title=f"{sel_store}: profit per night (₹)")
fig.update_layout(showlegend=False)
st.plotly_chart(fig, use_container_width=True)

sel_night = st.selectbox("3 · Pick a night to see its orders", sn.night_date.astype(str).tolist()[::-1])
orders = q("""select order_id, created_at_ist, customer_id, experiment_group, gmv, discount, refund_amount, delivery_fee,
                     rider_cost, store_cost_share, contribution_margin, delivered_minutes, on_time
              from fct_order_margin where store_id = ? and order_date = ? and is_night order by created_at_ist""",
           [sel_store, sel_night])
st.dataframe(orders, hide_index=True, use_container_width=True)
