"""M4 experiment readout + B1 halo effect.

Unit of randomisation: customer (assigned 28 Sep). Analysis: intent-to-treat over the
8 post-launch weeks, every assigned customer included (zeros for non-buyers).
Outputs: outputs/experiment_*.csv, metrics.json["experiment"], ["halo"], charts.
"""
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import con, OUT, CHARTS, save_metrics, welch, bootstrap_ci, two_prop, cuped

c = con()
up = c.sql("from fct_user_period order by customer_id").df()
pre = up[~up.is_post_launch].set_index("customer_id")
post = up[up.is_post_launch].set_index("customer_id")
pre = pre.loc[post.index]
g = post.experiment_group.values
T, C = g == "free_delivery", g == "control"

# ---------------------------------------------------------------- 1. validity
n_t, n_c = T.sum(), C.sum()
srm = stats.chisquare([n_t, n_c])
city_tab = pd.crosstab(post.city, post.experiment_group)
city_chi = stats.chi2_contingency(city_tab)
signup_days = (pd.Timestamp("2026-09-28") - pd.to_datetime(post.signup_date)).dt.days.values
balance = []
for name, arr in [("Pre-period orders per user", pre.orders.values),
                  ("Pre-period GMV per user", pre.gmv.values),
                  ("Pre-period contribution per user", pre.contribution_pre_store.values),
                  ("Tenure at launch (days)", signup_days)]:
    r = welch(arr[T], arr[C]); r["check"] = name; balance.append(r)
balance.append({"check": "City mix (chi-square)", "p": city_chi.pvalue})
balance.append({"check": f"Sample ratio {n_t} vs {n_c} (chi-square vs 50/50)", "p": srm.pvalue})
pd.DataFrame(balance).to_csv(OUT / "experiment_balance.csv", index=False)

fees = c.sql("""select experiment_group, delivery_fee, count(*) n from fct_order_margin
                where is_night group by all order by 1,2""").df()
fees.to_csv(OUT / "experiment_compliance.csv", index=False)
compliance = float(fees.query("experiment_group=='free_delivery' and delivery_fee==0").n.sum()
                   / fees.query("experiment_group=='free_delivery'").n.sum())

# ---------------------------------------------------------------- 2. effects
rows = []
def add(metric, y, x=None, kind="mean", primary=False):
    if kind == "prop":
        r = two_prop(int(y[T].sum()), n_t, int(y[C].sum()), n_c)
        r["boot_low"], r["boot_high"] = np.nan, np.nan
    else:
        r = welch(y[T], y[C])
        r["boot_low"], r["boot_high"] = bootstrap_ci(y[T], y[C], 1000)
        if x is not None:
            ya = cuped(y, x)
            rc = welch(ya[T], ya[C])
            r["cuped_ci_low"], r["cuped_ci_high"], r["cuped_p"] = rc["ci_low"], rc["ci_high"], rc["p"]
            r["variance_reduction"] = 1 - ya.var() / y.var()
    r["metric"], r["primary"] = metric, primary
    rows.append(r)

add("Night conversion (share of users with >=1 night order)", (post.night_orders > 0).values.astype(float), kind="prop")
add("Night orders per user", post.night_orders.values.astype(float), pre.orders.values)
add("Day orders per user", post.day_orders.values.astype(float), pre.day_orders.values)
add("All orders per user", post.orders.values.astype(float), pre.orders.values)
add("GMV per user (Rs)", post.gmv.values, pre.gmv.values)
add("Night contribution per user, before store cost (Rs)", post.night_contribution_pre_store.values, pre.contribution_pre_store.values)
add("Day contribution per user (Rs)", post.day_contribution.values, pre.day_contribution.values)
add("Total contribution per user, before store cost (Rs)  [PRIMARY]", post.contribution_pre_store.values,
    pre.contribution_pre_store.values, primary=True)

# order-level metrics (conditional on ordering at night -> selection caveat)
o = c.sql("""select experiment_group, gmv, contribution_pre_store, on_time, was_refunded
             from fct_order_margin where is_night order by order_id""").df()
ot, oc = o[o.experiment_group == "free_delivery"], o[o.experiment_group == "control"]
r = welch(ot.gmv.values, oc.gmv.values); r["metric"] = "Night AOV (Rs, per order)"; rows.append(r)
r = two_prop(int(ot.on_time.sum()), len(ot), int(oc.on_time.sum()), len(oc)); r["metric"] = "Guardrail: night on-time %"; rows.append(r)
r = two_prop(int(ot.was_refunded.sum()), len(ot), int(oc.was_refunded.sum()), len(oc)); r["metric"] = "Guardrail: night refund rate"; rows.append(r)
cx = c.sql("""select experiment_group, avg(case when status='CANCELLED' then 1.0 else 0 end) rate, count(*) n,
              sum(case when status='CANCELLED' then 1 else 0 end) k
              from int_orders where is_night group by 1""").df().set_index("experiment_group")
r = two_prop(int(cx.loc["free_delivery", "k"]), int(cx.loc["free_delivery", "n"]),
             int(cx.loc["control", "k"]), int(cx.loc["control", "n"])); r["metric"] = "Guardrail: night cancellation rate"; rows.append(r)

eff = pd.DataFrame(rows)
cols = ["metric", "control", "treatment", "diff", "rel_lift", "ci_low", "ci_high", "p", "boot_low", "boot_high",
        "cuped_ci_low", "cuped_ci_high", "cuped_p", "variance_reduction", "primary"]
eff = eff[[x for x in cols if x in eff]]
eff.to_csv(OUT / "experiment_effects.csv", index=False)

# ---------------------------------------------------------------- 3. novelty (weekly)
wk = c.sql("""select customer_id, date_diff('week', date '2026-09-28', order_date) + 1 as w, count(*) n
              from fct_order_margin where is_night group by all""").df()
grid = pd.MultiIndex.from_product([post.index, range(1, 9)], names=["customer_id", "w"])
wk = wk.set_index(["customer_id", "w"]).n.reindex(grid, fill_value=0).reset_index()
wk["grp"] = wk.customer_id.map(post.experiment_group)
weekly = []
for w in range(1, 9):
    s = wk[wk.w == w]
    r = welch(s[s.grp == "free_delivery"].n.values.astype(float), s[s.grp == "control"].n.values.astype(float))
    r["week"] = w; weekly.append(r)
weekly = pd.DataFrame(weekly)
weekly.to_csv(OUT / "experiment_weekly.csv", index=False)
slope = stats.linregress(weekly.week, weekly.rel_lift)
# user-level test: lift in weeks 1-2 vs weeks 7-8
def per_user(ws):
    return wk[wk.w.isin(ws)].groupby("customer_id").n.sum().reindex(post.index).values.astype(float)
early, late = per_user([1, 2]), per_user([7, 8])
d_early, d_late = early[T].mean() - early[C].mean(), late[T].mean() - late[C].mean()
diff_in_lift = (early - late)
dl = welch(diff_in_lift[T], diff_in_lift[C])

# ---------------------------------------------------------------- 4. heterogeneity
het = []
for city in sorted(post.city.unique()):
    m = (post.city == city).values
    for metric, y in [("Night orders per user", post.night_orders.values.astype(float)),
                      ("Total contribution per user (Rs)", post.contribution_pre_store.values)]:
        r = welch(y[T & m], y[C & m]); r["city"], r["metric"] = city, metric; het.append(r)
new = (signup_days < 90)
for label, m in [("New (<90 days tenure)", new), ("Tenured (>=90 days)", ~new)]:
    y = post.night_orders.values.astype(float)
    r = welch(y[T & m], y[C & m]); r["city"], r["metric"] = label, "Night orders per user"; het.append(r)
pd.DataFrame(het).to_csv(OUT / "experiment_heterogeneity.csv", index=False)

# ---------------------------------------------------------------- 5. power / MDE
y = post.contribution_pre_store.values
mde = 2.8 * np.sqrt(y[T].var() / n_t + y[C].var() / n_c)

# ---------------------------------------------------------------- 6. halo (B1)
itt_conv = eff.iloc[0]
itt_day = welch(post.day_orders.values[T].astype(float), post.day_orders.values[C].astype(float))
itt_day_cuped = welch(cuped(post.day_orders.values.astype(float), pre.day_orders.values)[T],
                      cuped(post.day_orders.values.astype(float), pre.day_orders.values)[C])
# First stage: the experiment moved night ORDERS (+15%) but not night CONVERSION (n.s.),
# so we instrument night orders, not "became a night user". A weak first stage on
# conversion would give a meaningless ratio (we tried it: CI spans -100 to +80).
itt_night = welch(post.night_orders.values[T].astype(float), post.night_orders.values[C].astype(float))
late_est = itt_day["diff"] / itt_night["diff"]
# bootstrap the IV (Wald) ratio
conv = post.night_orders.values.astype(float); day = post.day_orders.values.astype(float)
ti, ci_ = np.where(T)[0], np.where(C)[0]
from common import RNG
boots = []
for _ in range(1000):
    bt, bc = RNG.choice(ti, len(ti)), RNG.choice(ci_, len(ci_))
    fs = conv[bt].mean() - conv[bc].mean()
    boots.append((day[bt].mean() - day[bc].mean()) / fs)
late_ci = np.percentile(boots, [2.5, 97.5])
# descriptive (biased) DiD: adopters vs non-adopters, control group only (no treatment push)
ctrl = post[C].copy(); ctrl_pre = pre[C]
adopt = ctrl.night_orders > 0
did = ((ctrl.day_orders[adopt].mean() - ctrl_pre.day_orders[adopt].mean())
       - (ctrl.day_orders[~adopt].mean() - ctrl_pre.day_orders[~adopt].mean()))
pre_gap = ctrl_pre.day_orders[adopt].mean() - ctrl_pre.day_orders[~adopt].mean()
day_margin_per_order = float(c.sql("select avg(contribution_pre_store) from fct_order_margin where not is_night and is_post_launch").fetchall()[0][0])

# ---------------------------------------------------------------- charts
plt.figure(figsize=(7, 3.6))
plt.errorbar(weekly.week, weekly["diff"], yerr=[weekly["diff"] - weekly.ci_low, weekly.ci_high - weekly["diff"]],
             fmt="o-", capsize=4, color="#2563eb")
plt.axhline(0, color="grey", lw=0.8)
plt.title("Free delivery effect on night orders per user, by week since launch")
plt.xlabel("Week since launch"); plt.ylabel("Extra night orders per user")
plt.tight_layout(); plt.savefig(CHARTS / "experiment_weekly.png", dpi=150); plt.close()

prim = eff[eff.primary == True].iloc[0]
save_metrics("experiment", {
    "n_treatment": int(n_t), "n_control": int(n_c), "srm_p": srm.pvalue, "city_balance_p": city_chi.pvalue,
    "pre_orders_p": balance[0]["p"], "pre_contribution_p": balance[2]["p"], "compliance": compliance,
    "effects": eff.set_index("metric").to_dict(orient="index"),
    "weekly_rel_lift_first": float(weekly.rel_lift.iloc[0]), "weekly_rel_lift_last": float(weekly.rel_lift.iloc[-1]),
    "novelty_slope_per_week": slope.slope, "novelty_slope_p": slope.pvalue,
    "lift_weeks12": d_early, "lift_weeks78": d_late, "lift_decline_p": dl["p"],
    "lift_decline": dl["diff"], "lift_decline_ci": [dl["ci_low"], dl["ci_high"]],
    "mde_total_contribution": mde,
    "primary_diff": prim["diff"], "primary_ci": [prim["ci_low"], prim["ci_high"]], "primary_p": prim["p"],
    "free_delivery_8wk_impact_rs": prim["diff"] * n_t,
})
save_metrics("halo", {
    "itt_night_conversion": itt_conv["diff"], "itt_night_conversion_p": itt_conv["p"],
    "itt_night_orders": itt_night["diff"], "itt_night_orders_p": itt_night["p"], "itt_day_orders": itt_day["diff"],
    "itt_day_orders_ci": [itt_day["ci_low"], itt_day["ci_high"]], "itt_day_orders_p": itt_day["p"],
    "itt_day_orders_cuped_ci": [itt_day_cuped["ci_low"], itt_day_cuped["ci_high"]], "itt_day_orders_cuped_p": itt_day_cuped["p"],
    "day_orders_per_extra_night_order": late_est, "late_ci": list(late_ci),
    "day_margin_per_extra_night_order_rs": late_est * day_margin_per_order,
    "late_day_margin_ci_rs": list(late_ci * day_margin_per_order),
    "naive_did_day_orders": did, "pre_gap_adopters_vs_not": pre_gap,
    "day_margin_per_order": day_margin_per_order,
})
pd.set_option("display.width", 250)
print(pd.read_csv(OUT / "experiment_balance.csv").round(4).to_string())
print(eff.round(4).to_string())
print(weekly[["week", "control", "treatment", "diff", "rel_lift", "p"]].round(4).to_string())
print("slope", slope.slope, slope.pvalue, "early", d_early, "late", d_late, "decline p", dl["p"])
print(pd.read_csv(OUT / "experiment_heterogeneity.csv")[["city", "metric", "diff", "ci_low", "ci_high", "p", "rel_lift"]].round(4).to_string())
print("MDE", mde, "LATE", late_est, late_ci, "naive DiD", did, "pre gap", pre_gap, "compliance", compliance)
