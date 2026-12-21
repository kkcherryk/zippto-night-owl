"""M2 unit economics + company-level extras (closing hour, store consolidation, fee scenarios)."""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import con, OUT, CHARTS, save_metrics, ROOT

c = con()
cost = json.loads((ROOT / "data/raw/cost_sheet.json").read_text())
STORE = cost["night_store_cost_per_store_per_night_inr"]

# ---------- waterfall (post-launch, delivered) night vs day
wf = c.sql("""
  select case when is_night then 'Night' else 'Day' end as band, count(*) orders,
    avg(gmv) gmv, avg(discount) discount, avg(refund_amount) refund, avg(net_goods_value) net_goods,
    avg(goods_margin) goods_margin, avg(delivery_fee) fee, avg(net_revenue) net_revenue,
    avg(rider_cost) rider, avg(packaging_cost) packaging, avg(contribution_pre_store) pre_store,
    avg(store_cost_share) store, avg(contribution_margin) cm, sum(contribution_margin) total_cm
  from fct_order_margin where is_post_launch group by 1 order by 1""").df().set_index("band")
wf.round(2).to_csv(OUT / "margin_waterfall_day_night.csv")

def waterfall(ax, r, title):
    steps = [("Goods margin\n(22% of net)", r.goods_margin), ("Delivery fee", r.fee), ("Rider", -r.rider),
             ("Packaging", -r.packaging), ("Night store", -r.store)]
    run = 0
    for i, (lab, v) in enumerate(steps):
        ax.bar(i, v, bottom=run if v >= 0 else run + v, color="#16a34a" if v >= 0 else "#dc2626")
        ax.text(i, run + v + (3 if v >= 0 else -9), f"{v:+.0f}", ha="center", fontsize=8)
        run += v
    ax.bar(len(steps), run, color="#2563eb" if run >= 0 else "#7f1d1d")
    ax.text(len(steps), run + (3 if run >= 0 else -9), f"{run:+.1f}", ha="center", fontsize=9, weight="bold")
    ax.set_xticks(range(len(steps) + 1), [s[0] for s in steps] + ["Contribution"], fontsize=7)
    ax.axhline(0, color="grey", lw=0.8); ax.set_title(title, fontsize=10)

fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), sharey=True)
waterfall(axes[0], wf.loc["Day"], f"Day order (avg GMV Rs {wf.loc['Day'].gmv:.0f})")
waterfall(axes[1], wf.loc["Night"], f"Night order (avg GMV Rs {wf.loc['Night'].gmv:.0f})")
axes[0].set_ylabel("Rs per order"); plt.tight_layout(); plt.savefig(CHARTS / "margin_waterfall.png", dpi=150); plt.close()

# ---------- night by hour (00,01,02,03)
hr = c.sql("""select hour_ist, count(*) orders, count(*)/896.0 per_store_night, avg(contribution_pre_store) pre_store
              from fct_order_margin where is_night group by 1 order by 1""").df()
hr.to_csv(OUT / "night_by_hour.csv", index=False)

# ---------- closing-hour scenarios (assumption: store cost scales with hours open; lost orders do not move)
scen = []
for close in [1, 2, 3, 4]:
    k = hr[hr.hour_ist < close]
    contrib = (k.orders * k.pre_store).sum()
    for basis, sc in [("store cost pro-rata to hours", STORE * close / 4), ("store cost fixed per night", STORE)]:
        scen.append({"window": f"00:00-0{close}:00", "basis": basis, "orders": int(k.orders.sum()),
                     "contribution_pre_store": contrib, "store_cost": sc * 896,
                     "profit_8wk": contrib - sc * 896})
scen = pd.DataFrame(scen); scen.to_csv(OUT / "scenario_closing_hour.csv", index=False)

# ---------- store-night economics by city and group economics
city = c.sql("""select city, avg(orders) orders_per_night, sum(night_profit) profit_8wk, avg(night_profit) profit_per_night,
                       sum(contribution_pre_store)/sum(orders) pre_store_per_order
                from fct_store_night group by 1 order by profit_per_night desc""").df()
city["breakeven_orders"] = STORE / city.pre_store_per_order
city.to_csv(OUT / "store_night_by_city.csv", index=False)

grp = c.sql("""select experiment_group, avg(contribution_pre_store) pre_store, count(*) orders
               from fct_order_margin where is_night group by 1""").df().set_index("experiment_group")
be_control = STORE / grp.loc["control", "pre_store"]
be_free = STORE / grp.loc["free_delivery", "pre_store"]

# what if everyone paid Rs 25 at night (control economics)? volume per user would be the control rate
users = c.sql("select experiment_group, count(*) n from stg_experiment group by 1").df().set_index("experiment_group").n
night_per_user = c.sql("""select e.experiment_group, count(o.order_id)::double / count(distinct e.customer_id) r
   from stg_experiment e left join fct_order_margin o on o.customer_id = e.customer_id and o.is_night
   group by 1""").df().set_index("experiment_group").r
all_fee_orders = night_per_user["control"] * users.sum()
all_fee_profit = all_fee_orders * grp.loc["control", "pre_store"] - STORE * 896
all_free_orders = night_per_user["free_delivery"] * users.sum()
all_free_profit = all_free_orders * grp.loc["free_delivery", "pre_store"] - STORE * 896
actual_profit = float(c.sql("select sum(night_profit) from fct_store_night").fetchall()[0][0])

# keep only Bengaluru + Mumbai (the two cities near break-even), everyone pays Rs 25
bm = c.sql("""select sum(case when experiment_group='control' then 1 else 0 end) ctrl_orders,
                     count(distinct case when experiment_group='control' then customer_id end) ctrl_users
              from fct_order_margin where is_night and city in ('Bengaluru','Mumbai')""").df().iloc[0]
bm_users = c.sql("select count(*) from stg_customers where city in ('Bengaluru','Mumbai')").fetchall()[0][0]
bm_ctrl_users = c.sql("""select count(*) from stg_customers c join stg_experiment e using(customer_id)
                         where city in ('Bengaluru','Mumbai') and experiment_group='control'""").fetchall()[0][0]
bm_orders = bm.ctrl_orders / bm_ctrl_users * bm_users
bm_profit = bm_orders * grp.loc["control", "pre_store"] - STORE * 8 * 56

# recommended redesign: Bengaluru + Mumbai only, Rs 25 fee for all, choose closing hour
redesign = []
for close in [2, 3, 4]:
    r = c.sql(f"""select count(*) n, avg(contribution_pre_store) pre from fct_order_margin
                  where is_night and hour_ist < {close} and experiment_group='control' and city in ('Bengaluru','Mumbai')""").df().iloc[0]
    orders = r.n / bm_ctrl_users * bm_users
    for basis, frac in [("pro-rata", close / 4), ("fixed", 1.0)]:
        redesign.append({"close": close, "basis": basis, "orders_8wk": orders, "orders_per_store_night": orders / (8 * 56),
                         "profit_8wk": orders * r.pre - STORE * frac * 8 * 56})
redesign = pd.DataFrame(redesign); redesign.to_csv(OUT / "scenario_redesign.csv", index=False)

# ---------- cannibalisation: did day ordering fall after launch? (all users, weekly)
weekly = c.sql("""select week_no, count(*) filter (where not is_night) day_orders, count(*) filter (where is_night) night_orders,
                         sum(contribution_margin) contribution
                  from fct_order_margin group by 1 order by 1""").df()
weekly.to_csv(OUT / "weekly_orders.csv", index=False)
pre_day = weekly[weekly.week_no <= 8].day_orders.mean(); post_day = weekly[weekly.week_no > 8].day_orders.mean()

fig, ax = plt.subplots(figsize=(8, 3.4))
ax.bar(weekly.week_no, weekly.day_orders, color="#94a3b8", label="Day orders")
ax.bar(weekly.week_no, weekly.night_orders, bottom=weekly.day_orders, color="#1e3a8a", label="Night orders")
ax.axvline(8.5, color="#dc2626", ls="--"); ax.text(8.6, weekly.day_orders.max() * 1.05, "Night launch 28 Sep", color="#dc2626", fontsize=8)
ax.set_xlabel("Week (1 = 3 Aug)"); ax.set_ylabel("Delivered orders"); ax.legend(fontsize=8, loc="lower left")
ax.set_title("Weekly delivered orders: night delivery is additive, day volume steady")
plt.tight_layout(); plt.savefig(CHARTS / "weekly_orders.png", dpi=150); plt.close()

save_metrics("unit_economics", {
    "day": wf.loc["Day"].to_dict(), "night": wf.loc["Night"].to_dict(),
    "night_control_pre_store": grp.loc["control", "pre_store"], "night_free_pre_store": grp.loc["free_delivery", "pre_store"],
    "breakeven_orders_control": be_control, "breakeven_orders_free": be_free,
    "avg_orders_per_store_night": float(c.sql("select avg(orders) from fct_store_night").fetchall()[0][0]),
    "store_nights": 896, "night_profit_8wk": actual_profit,
    "city": city.set_index("city").to_dict(orient="index"),
    "by_hour": hr.set_index("hour_ist").to_dict(orient="index"),
    "scenario_closing": scen.to_dict(orient="records"),
    "scenario_all_pay_fee_profit_8wk": all_fee_profit, "scenario_all_free_profit_8wk": all_free_profit,
    "scenario_blr_mum_fee_profit_8wk": bm_profit, "scenario_blr_mum_orders_per_night": bm_orders / (8 * 56),
    "night_orders_per_user_control": night_per_user["control"], "night_orders_per_user_free": night_per_user["free_delivery"],
    "redesign": redesign.to_dict(orient="records"),
    "day_orders_per_week_pre": pre_day, "day_orders_per_week_post": post_day,
})
pd.set_option("display.width", 220)
print(wf.round(2).T.to_string()); print(hr.round(2).to_string()); print(scen.round(0).to_string()); print(city.round(1).to_string())
print(redesign.round(1).to_string()); print("BE control", be_control, "BE free", be_free, "actual", actual_profit, "all fee", all_fee_profit, "all free", all_free_profit,
      "BLR+MUM fee", bm_profit, bm_orders/(8*56), "day/wk pre", pre_day, "post", post_day)
