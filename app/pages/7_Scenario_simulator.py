import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from lib import setup, q, rs, OUT, CITIES

setup("Scenario simulator: what version of night delivery breaks even?", "🎛️")
st.caption("Baseline = the experiment's control group (₹25 fee) scaled to all customers. Demand at other fees is "
           "interpolated from the experiment (₹0 fee → +15% night orders over 8 weeks, fading to ~0% by week 8). "
           "Results are for 8 weeks; annual = x 6.5. These are estimates; the assumptions are listed below.")

eff = pd.read_csv(OUT / "experiment_effects.csv")
lift_8wk = float(eff[eff.metric == "Night orders per user"].rel_lift.iloc[0])
# Users per city come from the order table (customers who ever ordered); the 1,598 who never ordered add no night orders.
users = q("""select city, count(distinct customer_id) n_all,
                    count(distinct customer_id) filter (where experiment_group = 'control') n_ctrl
             from fct_order_margin group by 1""").set_index("city")
night = q("""select city, hour_ist, count(*) ctrl_orders, avg(goods_margin) goods_margin
             from fct_order_margin where is_night and experiment_group = 'control' group by 1, 2""")
night = night.join(users, on="city")
night["orders_at_25"] = night.ctrl_orders / night.n_ctrl * night.n_all   # 8-week orders if everyone paid ₹25

l, r = st.columns([1, 2])
with l:
    cities = st.multiselect("Cities with night delivery", CITIES, default=CITIES)
    fee = st.slider("Night delivery fee (₹)", 0, 40, 25)
    close = st.select_slider("Close at", options=[1, 2, 3, 4], value=4, format_func=lambda h: f"0{h}:00")
    lift_mode = st.radio("Demand response to a lower fee", ["8-week average (+15% at ₹0)", "Week-8 level (≈0%, novelty gone)"])
    lift0 = lift_8wk if lift_mode.startswith("8") else 0.0
    st.markdown("**Costs**")
    store_cost = st.number_input("Night store cost per store-night (₹)", 0, 10000, 2300, 100)
    basis = st.radio("Store cost if closing early", ["Scales with hours open", "Fixed per night"])
    rider = st.number_input("Rider cost per night order (₹)", 0, 200, 58)
    stores_per_city = st.number_input("Night stores per city", 1, 10, 4)
    pack = 7.0


def simulate(fee_value: float) -> dict:
    n = night[(night.city.isin(cities)) & (night.hour_ist < close)]
    # linear demand between ₹25 (baseline) and ₹0 (baseline x (1 + lift0)); extrapolated outside, floored at 0
    mult = max(0.0, 1 + lift0 * (25 - fee_value) / 25)
    orders = (n.orders_at_25 * mult).sum()
    contrib = (n.orders_at_25 * mult * (n.goods_margin + fee_value - rider - pack)).sum()
    nights = len(cities) * stores_per_city * 56
    sc = store_cost * (close / 4 if basis.startswith("Scales") else 1)
    profit = contrib - sc * nights
    per_order = contrib / orders if orders else 0
    return {"orders": orders, "orders_per_store_night": orders / nights if nights else 0, "contribution": contrib,
            "store_cost": sc * nights, "profit": profit, "breakeven": sc / per_order if per_order > 0 else np.inf}


with r:
    if not cities:
        st.warning("Pick at least one city.")
        st.stop()
    s = simulate(fee)
    c = st.columns(2)
    c[0].metric("Profit, 8 weeks", rs(s["profit"]))
    c[1].metric("Profit, per year", rs(s["profit"] * 6.5))
    c = st.columns(2)
    c[0].metric("Orders / store-night", f"{s['orders_per_store_night']:.1f}")
    c[1].metric("Break-even orders / store-night", "never" if np.isinf(s["breakeven"]) else f"{s['breakeven']:.1f}")
    curve = pd.DataFrame([{"fee": x, **simulate(x)} for x in range(0, 41)])
    fig = px.line(curve, x="fee", y="profit", title="8-week night profit vs delivery fee (other settings as chosen)",
                  labels={"fee": "Night delivery fee (₹)", "profit": "Profit (₹)"})
    fig.add_hline(y=0, line_color="grey"); fig.add_vline(x=fee, line_dash="dot")
    st.plotly_chart(fig, use_container_width=True)
    rows = []
    for city in cities:
        n = night[(night.city == city) & (night.hour_ist < close)]
        mult = max(0.0, 1 + lift0 * (25 - fee) / 25)
        contrib = (n.orders_at_25 * mult * (n.goods_margin + fee - rider - pack)).sum()
        sc = store_cost * (close / 4 if basis.startswith("Scales") else 1) * stores_per_city * 56
        rows.append({"city": city, "orders_per_store_night": (n.orders_at_25 * mult).sum() / (stores_per_city * 56),
                     "profit_8wk": contrib - sc})
    st.dataframe(pd.DataFrame(rows).style.format({"orders_per_store_night": "{:.1f}", "profit_8wk": "₹{:,.0f}"}),
                 hide_index=True, use_container_width=True)

st.markdown("""
**Assumptions (be sceptical of these)**
1. Customers who lose late hours don't move their order earlier. If some do, closing early looks better than shown.
2. Demand responds linearly to the fee between ₹0 and ₹25. Fees above ₹25 are an extrapolation and were never tested.
3. "Scales with hours open" assumes store staff and power are paid by the hour. If the ₹2,300 is a fixed nightly cost,
   pick "Fixed per night". **That one choice decides whether closing at 2 AM helps**, so confirm it with Finance.
4. Basket size and goods margin stay the same as observed. Rider cost per order is flat across the night.
""")
