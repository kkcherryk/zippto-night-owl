"""B2: 4-week night demand forecast (daily delivered night orders, total and by city).

Models compared on a 14-day holdout: seasonal naive (same weekday last week),
ETS (additive damped trend + weekly seasonality), SARIMA(1,0,1)(0,1,1,7).
Best by MAPE is refit on all 56 days and forecast 28 days with 80% and 95% intervals.
"""
import warnings
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from statsmodels.tsa.exponential_smoothing.ets import ETSModel
from statsmodels.tsa.statespace.sarimax import SARIMAX
from common import con, OUT, CHARTS, save_metrics

warnings.filterwarnings("ignore")
c = con()
daily = c.sql("""select order_date d, city, count(*) n from fct_order_margin where is_night group by all""").df()
daily["d"] = pd.to_datetime(daily.d)
piv = daily.pivot(index="d", columns="city", values="n").asfreq("D").fillna(0)
piv["Total"] = piv.sum(axis=1)
H, HOLD = 28, 14


def mape(a, f):
    return float(np.mean(np.abs(a - f) / a))


def fit(name, y):
    if name == "ETS":
        return ETSModel(y, error="add", trend="add", damped_trend=True, seasonal="add", seasonal_periods=7).fit(disp=False)
    if name == "SARIMA":
        return SARIMAX(y, order=(1, 0, 1), seasonal_order=(0, 1, 1, 7)).fit(disp=False)


def predict(name, y, h):
    """Returns mean, lo80, hi80, lo95, hi95."""
    if name == "Seasonal naive":
        m = np.tile(y.values[-7:], h // 7 + 1)[:h]
        resid = (y - y.shift(7)).dropna().std()
        k = np.sqrt(np.arange(1, h + 1) / 7 + 1)
        return m, m - 1.28 * resid * k, m + 1.28 * resid * k, m - 1.96 * resid * k, m + 1.96 * resid * k
    res = fit(name, y)
    if name == "ETS":
        p = res.get_prediction(start=len(y), end=len(y) + h - 1)
        s80, s95 = p.summary_frame(alpha=0.2), p.summary_frame(alpha=0.05)
        return s80["mean"].values, s80["pi_lower"].values, s80["pi_upper"].values, s95["pi_lower"].values, s95["pi_upper"].values
    p = res.get_forecast(h)
    c80, c95 = p.conf_int(alpha=0.2).values, p.conf_int(alpha=0.05).values
    return p.predicted_mean.values, c80[:, 0], c80[:, 1], c95[:, 0], c95[:, 1]


models = ["Seasonal naive", "ETS", "SARIMA"]
bt_rows, fc_rows = [], []
for series in piv.columns:
    y = piv[series]
    train, test = y.iloc[:-HOLD], y.iloc[-HOLD:]
    scores = {m: mape(test.values, predict(m, train, HOLD)[0]) for m in models}
    best = min(scores, key=scores.get)
    for m, s in scores.items():
        bt_rows.append({"series": series, "model": m, "holdout_mape": s, "chosen": m == best})
    mean, l80, h80, l95, h95 = predict(best, y, H)
    idx = pd.date_range(y.index[-1] + pd.Timedelta(days=1), periods=H)
    for i, d in enumerate(idx):
        fc_rows.append({"series": series, "date": d.date(), "model": best, "forecast": mean[i],
                        "lo80": l80[i], "hi80": h80[i], "lo95": l95[i], "hi95": h95[i]})

bt = pd.DataFrame(bt_rows); fc = pd.DataFrame(fc_rows)
bt.to_csv(OUT / "forecast_backtest.csv", index=False); fc.to_csv(OUT / "forecast_4wk.csv", index=False)
piv.reset_index().to_csv(OUT / "night_daily_actuals.csv", index=False)

tot = fc[fc.series == "Total"].copy(); tot["date"] = pd.to_datetime(tot.date)
tot["week"] = (np.arange(len(tot)) // 7) + 1
wk = tot.groupby("week").agg(forecast=("forecast", "sum"), lo95=("lo95", "sum"), hi95=("hi95", "sum"))
per_store_night = tot.forecast.mean() / 16

fig, ax = plt.subplots(figsize=(9, 3.6))
ax.plot(piv.index, piv.Total, color="#1e3a8a", label="Actual")
ax.plot(tot.date, tot.forecast, color="#ea580c", label=f"Forecast ({tot.model.iloc[0]})")
ax.fill_between(tot.date, tot.lo95, tot.hi95, color="#ea580c", alpha=0.15, label="95% interval")
ax.fill_between(tot.date, tot.lo80, tot.hi80, color="#ea580c", alpha=0.25, label="80% interval")
ax.set_ylabel("Night orders per day"); ax.legend(fontsize=8); ax.set_title("Night orders: last 8 weeks and 4-week forecast")
plt.tight_layout(); plt.savefig(CHARTS / "forecast.png", dpi=150); plt.close()

save_metrics("forecast", {
    "chosen_model_total": bt[(bt.series == "Total") & bt.chosen].model.iloc[0],
    "holdout_mape_total": bt[(bt.series == "Total") & bt.chosen].holdout_mape.iloc[0],
    "backtest": bt.to_dict(orient="records"),
    "weekly_total": wk.reset_index().to_dict(orient="records"),
    "forecast_28d_total": float(tot.forecast.sum()),
    "forecast_orders_per_store_night": per_store_night,
    "last_4wk_actual_per_day": float(piv.Total.iloc[-28:].mean()),
    "first_4wk_actual_per_day": float(piv.Total.iloc[:28].mean()),
})
print(bt.round(3).to_string()); print(wk.round(0).to_string()); print("per store night", per_store_night,
      piv.Total.iloc[:28].mean(), piv.Total.iloc[-28:].mean())
