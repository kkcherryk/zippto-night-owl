"""Render report/report.md (and .html, .pdf) from report/template.md + outputs/*.

Every number in the report comes from outputs/metrics.json or the outputs CSVs,
so the report can never drift from the queries.
"""
import json
import shutil
import subprocess
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REP = ROOT / "report"
OUT = ROOT / "outputs"
m = json.loads((OUT / "metrics.json").read_text())
ue, ex, ha, fc = m["unit_economics"], m["experiment"], m["halo"], m["forecast"]
eff = ex["effects"]


def rs(x, d=0):
    return f"₹{x:,.{d}f}" if x >= 0 else f"−₹{abs(x):,.{d}f}"


def lakh(x):
    return f"₹{x / 1e5:,.2f} lakh" if x >= 0 else f"−₹{abs(x) / 1e5:,.2f} lakh"


def sp(x, d=0):
    """Signed percent without a misleading '-0%'."""
    return "0%" if round(abs(x) * 100, d) == 0 else f"{x:+.{d}%}"


def p(x):
    return "<0.001" if x < 0.001 else f"{x:.3f}"


def table(df: pd.DataFrame) -> str:
    return df.to_markdown(index=False)


dq = pd.read_parquet(ROOT / "app/data/dq_issue_log.parquet")
dq_t = dq[["step", "issue", "rows_affected", "fix", "rows_before", "rows_after"]].copy()
dq_t.columns = ["#", "Issue", "Rows affected", "Fix", "Rows before", "Rows after"]
for col in ["Rows affected", "Rows before", "Rows after"]:
    dq_t[col] = dq_t[col].map("{:,}".format)
ic = pd.read_parquet(ROOT / "app/data/dq_integrity_checks.parquet")
ic.columns = ["Check", "Rows found"]

band = pd.read_parquet(ROOT / "app/data/mart_margin_by_band_city.parquet")
bt = band[band.city.isna()].copy()
bt["hour_band"] = bt.hour_band.fillna("All hours")
bt = bt[["hour_band", "orders", "gmv_per_order", "net_revenue_per_order", "rider_cost_per_order",
         "store_cost_per_order", "contribution_margin_per_order", "total_contribution"]]
bt.columns = ["Hour band", "Orders", "AOV ₹", "Net revenue ₹", "Rider ₹", "Night store ₹", "Margin / order ₹", "Total margin ₹"]
bt["Orders"] = bt["Orders"].map("{:,}".format); bt["Total margin ₹"] = bt["Total margin ₹"].map("{:,.0f}".format)

nc = band[(band.hour_band == "1 Night (00-04)") & band.city.notna()][
    ["city", "orders", "contribution_pre_store_per_order", "store_cost_per_order", "contribution_margin_per_order"]]
sn = pd.read_csv(OUT / "store_night_by_city.csv")
nc = nc.merge(sn[["city", "orders_per_night", "breakeven_orders", "profit_8wk"]], on="city").sort_values("profit_8wk", ascending=False)
nc.columns = ["City", "Night orders", "Margin before store ₹", "Store cost / order ₹", "Margin / order ₹",
              "Orders / store-night", "Break-even orders", "Night profit, 8 wk ₹"]
nc["Night profit, 8 wk ₹"] = nc["Night profit, 8 wk ₹"].map("{:,.0f}".format)
nc = nc.round(1)

grp = pd.read_parquet(ROOT / "app/data/mart_night_margin_by_group.parquet")
grp = grp[grp.city.isna() & grp.experiment_group.notna()][
    ["experiment_group", "orders", "gmv_per_order", "net_revenue_per_order", "contribution_pre_store_per_order",
     "store_cost_per_order", "contribution_margin_per_order"]]
grp.columns = ["Group", "Night orders", "AOV ₹", "Net revenue ₹", "Margin before store ₹", "Store cost ₹", "Margin / order ₹"]

e = pd.read_csv(OUT / "experiment_effects.csv")
e_t = pd.DataFrame({
    "Metric": e.metric.str.replace("  [PRIMARY]", " **(primary)**", regex=False),
    "Control": e.control.map(lambda v: f"{v:,.3f}"), "Free delivery": e.treatment.map(lambda v: f"{v:,.3f}"),
    "Difference": e["diff"].map(lambda v: f"{v:+,.3f}"), "Lift": e.rel_lift.map(lambda v: f"{v:+.1%}"),
    "95% CI": [f"{a:+,.3f} to {b:+,.3f}" for a, b in zip(e.ci_low, e.ci_high)],
    "p": e.p.map(p),
    "CUPED 95% CI": [("" if pd.isna(a) else f"{a:+,.3f} to {b:+,.3f}") for a, b in zip(e.cuped_ci_low, e.cuped_ci_high)]})
bal = pd.read_csv(OUT / "experiment_balance.csv")
bal_t = pd.DataFrame({"Check": bal.check, "Control": bal.control.map(lambda v: "" if pd.isna(v) else f"{v:,.2f}"),
                      "Free delivery": bal.treatment.map(lambda v: "" if pd.isna(v) else f"{v:,.2f}"), "p": bal.p.map(p)})
wk = pd.read_csv(OUT / "experiment_weekly.csv")
wk_t = pd.DataFrame({"Week": wk.week, "Control": wk.control.round(4), "Free delivery": wk.treatment.round(4),
                     "Lift": wk.rel_lift.map(sp), "p": wk.p.map(p)})
het = pd.read_csv(OUT / "experiment_heterogeneity.csv")
het_t = pd.DataFrame({"Segment": het.city, "Metric": het.metric, "Difference": het["diff"].map(lambda v: f"{v:+.3f}"),
                      "95% CI": [f"{a:+.3f} to {b:+.3f}" for a, b in zip(het.ci_low, het.ci_high)], "p": het.p.map(p)})
fb = pd.read_csv(OUT / "forecast_backtest.csv")
fb_t = fb[fb.series == "Total"][["model", "holdout_mape", "chosen"]].copy()
fb_t["holdout_mape"] = fb_t.holdout_mape.map("{:.1%}".format); fb_t.columns = ["Model", "14-day holdout MAPE", "Chosen"]
fw = pd.DataFrame(fc["weekly_total"]).round(0); fw.columns = ["Forecast week", "Night orders", "Low (sum of daily 95%)", "High"]
sc = pd.read_csv(OUT / "scenario_closing_hour.csv")
sc_t = pd.DataFrame({"Night window": sc.window, "Store cost basis": sc.basis, "Orders, 8 wk": sc.orders.map("{:,}".format),
                     "Night profit, 8 wk": sc.profit_8wk.map(lakh)})
rd = pd.read_csv(OUT / "scenario_redesign.csv")
rd_t = pd.DataFrame({"Close at": rd.close.map(lambda h: f"0{h}:00"), "Store cost": rd.basis,
                     "Orders / store-night": rd.orders_per_store_night.round(1), "Night profit, 8 wk": rd.profit_8wk.map(lakh)})
rd4 = rd[(rd.close == 4)].iloc[0]; rd2p = rd[(rd.close == 2) & (rd.basis == "pro-rata")].iloc[0]
rd2f = rd[(rd.close == 2) & (rd.basis == "fixed")].iloc[0]
city = ue["city"]
qa_path = ROOT / "outputs" / "questions_answers.md"
questions = qa_path.read_text(encoding="utf-8") if qa_path.exists() else (
    "> **Pending:** the 12 business questions were not in the dataset zip. Paste them in and each one gets "
    "`sql/04_questions/qNN.sql` plus a row in this table.\n\n"
    "| # | Question | Answer | Query |\n|---|---|---|---|\n" + "\n".join(f"| {i} | | | `sql/04_questions/q{i:02d}.sql` |" for i in range(1, 13)))

gg = lambda name: grp[grp.Group == name].iloc[0]
v = dict(
    night_cm=rs(ue["night"]["cm"], 2), night_pre=rs(ue["night"]["pre_store"], 2), night_store=rs(ue["night"]["store"], 2),
    day_cm=rs(ue["day"]["cm"], 2), night_aov=rs(ue["night"]["gmv"]), day_aov=rs(ue["day"]["gmv"]),
    night_loss=lakh(ue["night_profit_8wk"]), night_loss_year=lakh(ue["night_profit_8wk"] * 6.5),
    ctrl_cm=rs(gg("control")["Margin / order ₹"], 2), free_cm=rs(gg("free_delivery")["Margin / order ₹"], 2),
    ctrl_pre=rs(ue["night_control_pre_store"], 2), free_pre=rs(ue["night_free_pre_store"], 2),
    be_ctrl=f"{ue['breakeven_orders_control']:.0f}", be_free=f"{ue['breakeven_orders_free']:.0f}",
    orders_sn=f"{ue['avg_orders_per_store_night']:.1f}",
    blr_on=f"{city['Bengaluru']['orders_per_night']:.0f}", mum_on=f"{city['Mumbai']['orders_per_night']:.0f}",
    hyd_on=f"{city['Hyderabad']['orders_per_night']:.0f}", gur_on=f"{city['Gurugram']['orders_per_night']:.0f}",
    gh_loss=lakh(city["Hyderabad"]["profit_8wk"] + city["Gurugram"]["profit_8wk"]),
    gh_per_night=rs(-(city["Hyderabad"]["profit_per_night"] + city["Gurugram"]["profit_per_night"]) / 2),
    bm_loss=lakh(city["Bengaluru"]["profit_8wk"] + city["Mumbai"]["profit_8wk"]),
    h0=f"{ue['by_hour']['0']['per_store_night']:.1f}", h3=f"{ue['by_hour']['3']['per_store_night']:.1f}",
    day_pre=f"{ue['day_orders_per_week_pre']:,.0f}", day_post=f"{ue['day_orders_per_week_post']:,.0f}",
    n_t=f"{ex['n_treatment']:,}", n_c=f"{ex['n_control']:,}", srm_p=p(ex["srm_p"]), city_p=p(ex["city_balance_p"]),
    pre_p=p(ex["pre_orders_p"]), compliance=f"{ex['compliance']:.0%}",
    night_lift=f"{eff['Night orders per user']['rel_lift']:+.1%}", night_lift_p=p(eff["Night orders per user"]["p"]),
    conv_diff=f"{ha['itt_night_conversion'] * 100:+.2f} points", conv_p=p(ha["itt_night_conversion_p"]),
    prim=rs(ex["primary_diff"], 2), prim_lo=rs(ex["primary_ci"][0], 2), prim_hi=rs(ex["primary_ci"][1], 2),
    prim_p=p(ex["primary_p"]), fd_impact=lakh(ex["free_delivery_8wk_impact_rs"]),
    fd_impact_year=lakh(ex["free_delivery_8wk_impact_rs"] * 6.5), mde=rs(ex["mde_total_contribution"], 2),
    w1=sp(ex['weekly_rel_lift_first']), w8=sp(ex['weekly_rel_lift_last']), fd_save=lakh(-ex["free_delivery_8wk_impact_rs"]),
    slope=f"{ex['novelty_slope_per_week'] * 100:.1f}", slope_p=p(ex["novelty_slope_p"]),
    l12=f"{ex['lift_weeks12']:.3f}", l78=f"{ex['lift_weeks78']:.3f}", decline_p=p(ex["lift_decline_p"]),
    day_itt=f"{ha['itt_day_orders']:+.3f}", day_itt_lo=f"{ha['itt_day_orders_cuped_ci'][0]:+.3f}",
    day_itt_hi=f"{ha['itt_day_orders_cuped_ci'][1]:+.3f}", day_itt_p=p(ha["itt_day_orders_cuped_p"]),
    iv=f"{ha['day_orders_per_extra_night_order']:.2f}", iv_lo=f"{ha['late_ci'][0]:+.2f}", iv_hi=f"{ha['late_ci'][1]:+.2f}",
    iv_rs=rs(ha["day_margin_per_extra_night_order_rs"]), iv_rs_lo=rs(ha["late_day_margin_ci_rs"][0]),
    iv_rs_hi=rs(ha["late_day_margin_ci_rs"][1]), did=f"{ha['naive_did_day_orders']:+.3f}",
    fc_model=fc["chosen_model_total"], fc_mape=f"{fc['holdout_mape_total']:.1%}",
    fc_per_sn=f"{fc['forecast_orders_per_store_night']:.1f}", fc_week=f"{fc['weekly_total'][0]['forecast']:,.0f}",
    first4=f"{fc['first_4wk_actual_per_day']:.0f}", last4=f"{fc['last_4wk_actual_per_day']:.0f}",
    rd4=lakh(rd4.profit_8wk), rd4_on=f"{rd4.orders_per_store_night:.0f}", rd2p=lakh(rd2p.profit_8wk), rd2f=lakh(rd2f.profit_8wk),
    raw_rows=f"{dq.rows_before.iloc[0]:,}", clean_orders=f"{dq.rows_after.iloc[4]:,}", delivered=f"{dq.rows_after.iloc[5]:,}",
    dq_table=table(dq_t), ic_table=table(ic), band_table=table(bt), city_table=table(nc), grp_table=table(grp.round(2)),
    eff_table=table(e_t), bal_table=table(bal_t), wk_table=table(wk_t), het_table=table(het_t), fb_table=table(fb_t),
    fw_table=table(fw), sc_table=table(sc_t), rd_table=table(rd_t), questions=questions,
    question_sql="\n\n".join(f"```sql\n{f.read_text(encoding='utf-8').strip()}\n```" for f in sorted((ROOT / "sql/04_questions").glob("q*.sql"))),
)

tmpl = (REP / "template.md").read_text(encoding="utf-8")
md = tmpl.format(**v)
(REP / "report.md").write_text(md, encoding="utf-8")
memo = md.split("<!-- MEMO START -->")[1].split("<!-- MEMO END -->")[0].strip()
(REP / "cfo_memo.md").write_text(memo + "\n", encoding="utf-8")

import markdown
css = """body{font-family:Segoe UI,Arial,sans-serif;max-width:980px;margin:32px auto;color:#111;line-height:1.5;font-size:13px}
table{border-collapse:collapse;margin:10px 0;font-size:11.5px}th,td{border:1px solid #ccc;padding:4px 7px;text-align:left}
th{background:#eef2ff}h1{color:#1e3a8a}h2{color:#1e3a8a;border-bottom:2px solid #1e3a8a;padding-top:6px}
img{max-width:100%}code{background:#f3f4f6;padding:1px 4px}blockquote{border-left:4px solid #1e3a8a;margin:0;padding:4px 12px;background:#f8fafc}
.memo{border:2px solid #1e3a8a;padding:4px 18px;page-break-after:always}@media print{h2{page-break-after:avoid}table{page-break-inside:avoid}}"""
body = markdown.markdown(md, extensions=["tables", "fenced_code"])
body = body.replace("<!-- MEMO START -->", '<div class="memo">').replace("<!-- MEMO END -->", "</div>")
html = f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Zippto Night Owl report</title><style>{css}</style></head><body>{body}</body></html>"
(REP / "report.html").write_text(html, encoding="utf-8")

edge = shutil.which("msedge") or r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
(REP / "report.pdf").unlink(missing_ok=True)
if Path(edge).exists():
    import tempfile
    profile = tempfile.mkdtemp(prefix="edge-pdf-")  # separate profile so a running Edge doesn't swallow the job
    subprocess.run([edge, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={profile}",
                    f"--print-to-pdf={REP / 'report.pdf'}", (REP / "report.html").as_uri()], check=False, capture_output=True,
                   timeout=120)
    import time
    for _ in range(30):  # Edge hands the print job to a child process; wait for the file
        if (REP / "report.pdf").exists():
            break
        time.sleep(1)
print("wrote report.md, cfo_memo.md, report.html", "+ report.pdf" if (REP / "report.pdf").exists() else "")
