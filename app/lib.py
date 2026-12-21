"""Shared data access, filters and formatting for the dashboard."""
from __future__ import annotations
from pathlib import Path
import duckdb
import pandas as pd
import plotly.io as pio
import streamlit as st

pio.templates.default = "plotly_white"
pio.templates["plotly_white"].layout.colorway = ["#1e3a8a", "#94a3b8", "#ea580c", "#16a34a", "#7c3aed", "#dc2626"]
pio.templates["plotly_white"].layout.font = dict(family="Source Sans Pro, Segoe UI, sans-serif", size=13, color="#0f172a")
pio.templates["plotly_white"].layout.margin = dict(t=50, l=10, r=10, b=10)

APP = Path(__file__).parent
DATA = APP / "data"
OUT = APP.parent / "outputs"
CITIES = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
BANDS = ["1 Night (00-04)", "2 Morning (04-11)", "3 Afternoon (11-17)", "4 Evening (17-22)", "5 Late (22-24)"]
GROUPS = ["control", "free_delivery"]


@st.cache_resource
def db() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    for f in DATA.glob("*.parquet"):
        con.execute(f"create view {f.stem} as select * from read_parquet('{f.as_posix()}')")
    return con


def q(sql: str, params: list | None = None) -> pd.DataFrame:
    return db().execute(sql, params or []).df()


def _keep(key: str, default):
    """Keep a filter's value when the user switches pages."""
    store = f"_{key}"
    if store not in st.session_state:
        st.session_state[store] = default
    st.session_state[key] = st.session_state[store]


def _save(key: str):
    st.session_state[f"_{key}"] = st.session_state[key]


def filters() -> dict:
    """Global filters in the sidebar: city, hour band, week, experiment group."""
    st.sidebar.header("Filters")
    for k, d in [("f_city", CITIES), ("f_band", BANDS), ("f_group", GROUPS), ("f_weeks", (1, 16))]:
        _keep(k, d)
    st.sidebar.multiselect("City", CITIES, key="f_city", on_change=_save, args=("f_city",))
    st.sidebar.multiselect("Hour band (IST)", BANDS, key="f_band", on_change=_save, args=("f_band",))
    st.sidebar.multiselect("Experiment group", GROUPS, key="f_group", on_change=_save, args=("f_group",))
    st.sidebar.slider("Week (1 = 3 Aug, 9 = night launch 28 Sep)", 1, 16, key="f_weeks", on_change=_save, args=("f_weeks",))
    st.sidebar.caption("Margin = contribution after rider, packaging and night store cost. "
                       "All times IST. Delivered orders only.")
    f = {k: st.session_state[k] for k in ["f_city", "f_band", "f_group", "f_weeks"]}
    if not (f["f_city"] and f["f_band"] and f["f_group"]):
        st.warning("Pick at least one value in every filter.")
        st.stop()
    return f


def where(f: dict, alias: str = "") -> tuple[str, list]:
    a = f"{alias}." if alias else ""
    sql = (f"{a}city in (select unnest(?)) and {a}hour_band in (select unnest(?)) "
           f"and {a}experiment_group in (select unnest(?)) and {a}week_no between ? and ?")
    return sql, [f["f_city"], f["f_band"], f["f_group"], f["f_weeks"][0], f["f_weeks"][1]]


def kpis(f: dict, extra: str = "true") -> pd.Series:
    w, p = where(f)
    return q(f"""
      select count(*) orders, sum(gmv) gmv, avg(gmv) aov, avg(contribution_margin) margin_per_order,
             sum(contribution_margin) margin,
             avg(case when on_time then 1.0 else 0 end) on_time,
             (select avg(case when n > 1 then 1.0 else 0 end) from
                (select customer_id, count(*) n from fct_order_margin where {w} and {extra} group by 1)) repeat_rate,
             count(distinct customer_id) customers
      from fct_order_margin where {w} and {extra}""", p + p).iloc[0]


def rs(x: float, d: int = 0) -> str:
    if pd.isna(x):
        return "-"
    sign, x = ("−" if x < 0 else ""), abs(x)
    if x >= 1e7:
        return f"{sign}₹{x / 1e7:.2f} Cr"
    if x >= 1e5:
        return f"{sign}₹{x / 1e5:.2f} L"
    return f"{sign}₹{x:,.{d}f}"


def pct(x: float, d: int = 1) -> str:
    return "-" if pd.isna(x) else f"{x * 100:.{d}f}%"


CSS = """
<style>
.block-container {padding-top: 2.2rem; max-width: 1280px;}
h1 {font-weight: 800; letter-spacing: -0.02em; color: #0f172a;}
h2, h3 {color: #1e3a8a; letter-spacing: -0.01em;}
[data-testid="stMetric"] {background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 14px;
  padding: 14px 18px; box-shadow: 0 1px 2px rgba(15,23,42,.04);}
[data-testid="stMetricValue"] {font-weight: 750; color: #0f172a; white-space: normal;}
[data-testid="stMetricLabel"] p {color: #475569; font-weight: 600; text-transform: uppercase; font-size: .72rem;
  letter-spacing: .04em;}
[data-testid="stSidebar"] {background: #0f172a;}
[data-testid="stSidebar"] * {color: #e2e8f0 !important;}
[data-testid="stSidebar"] [data-baseweb="tag"] {background: #1e3a8a !important;}
[data-testid="stSidebar"] [data-baseweb="select"] > div {background: #1e293b !important; border-color: #334155 !important;}
.zn-hero {background: linear-gradient(120deg, #0f172a 0%, #1e3a8a 60%, #4338ca 100%); color: #fff;
  border-radius: 18px; padding: 22px 26px; margin: 4px 0 18px;}
.zn-hero b {color: #fde68a;}
.zn-hero .zn-kicker {text-transform: uppercase; letter-spacing: .12em; font-size: .72rem; opacity: .75;}
.zn-hero .zn-big {font-size: 1.35rem; font-weight: 750; margin: 4px 0 6px; line-height: 1.35;}
</style>
"""


def setup(title: str, icon: str = "🌙"):
    st.set_page_config(page_title=f"{title} · Zippto Night Owl", page_icon=icon, layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)
    st.sidebar.markdown("### 🌙 Zippto Night Owl")
    st.title(title)


def hero(kicker: str, big: str, small: str = ""):
    st.markdown(f'<div class="zn-hero"><div class="zn-kicker">{kicker}</div><div class="zn-big">{big}</div>'
                f'<div>{small}</div></div>', unsafe_allow_html=True)
