"""Shared data access, filters and formatting for the dashboard."""
from __future__ import annotations
from pathlib import Path
import duckdb
import pandas as pd
import plotly.io as pio
import streamlit as st

pio.templates["plotly_white"].layout.margin = dict(t=50, l=10, r=10, b=10)
pio.templates["plotly_white"].layout.colorway = ["#ff8a4c", "#b8aca2", "#7ee2a8", "#e8c27a", "#8fb8d8", "#f0605a"]
pio.templates.default = "plotly_white"
NIGHT, DAY, GOOD, BAD = "#ff8a4c", "#b8aca2", "#5fc48f", "#f0605a"  # one meaning per colour, on every page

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


PERIODS = {"All 16 weeks": (1, 16), "Since night delivery started": (9, 16), "Before night delivery": (1, 8),
           "Last 4 weeks": (13, 16), "Choose weeks": None}
BAND_NAMES = dict(zip(BANDS, ["Night", "Morning", "Afternoon", "Evening", "Late"]))
GROUP_NAMES = {"Everyone": GROUPS, "Pays ₹25": ["control"], "Free": ["free_delivery"]}
DEFAULTS = {"f_period": "All 16 weeks", "f_weeks": (1, 16), "f_city": [], "f_band": [], "f_group": "Everyone"}


def week_name(n: int) -> str:
    return (pd.Timestamp("2026-08-03") + pd.Timedelta(weeks=n - 1)).strftime("%d %b").lstrip("0")


def _save(key: str):
    st.session_state[f"_{key}"] = st.session_state[key]


def _clear():
    for k, v in DEFAULTS.items():
        st.session_state[f"_{k}"] = v


def filters() -> dict:
    """Filters in the sidebar: week, time of day, city and experiment group. Choosing nothing means everything."""
    for k, v in DEFAULTS.items():  # keep the choices when the reader moves to another page
        st.session_state[k] = st.session_state.setdefault(f"_{k}", v)
    keep = lambda k: dict(key=k, on_change=_save, args=(k,))
    with st.session_state.get("_filters_go_here", st.sidebar):
        st.subheader("Filters")
        st.selectbox("When", list(PERIODS), **keep("f_period"))
        weeks = PERIODS.get(st.session_state.f_period)
        if weeks is None:
            weeks = st.select_slider("Weeks starting", range(1, 17), format_func=week_name, **keep("f_weeks"))
        st.pills("City", CITIES, selection_mode="multi", **keep("f_city"))
        st.pills("Time of day", BANDS, selection_mode="multi", format_func=BAND_NAMES.get, help="India time. Night: 12 to 4 AM. Morning: 4 to 11 AM. "
                 "Afternoon: 11 AM to 5 PM. Evening: 5 to 10 PM. Late: 10 PM to midnight.", **keep("f_band"))
        st.segmented_control("Night delivery fee", list(GROUP_NAMES), help="The two groups of the free delivery test. The fee only "
                             "differs at night.", **keep("f_group"))
        chosen = {k: st.session_state[k] for k in DEFAULTS}
        changed = any(chosen[k] != v for k, v in DEFAULTS.items() if k != "f_weeks")
        st.button("Clear filters", icon=":material/close:", type="tertiary", on_click=_clear, disabled=not changed)
    group = chosen["f_group"] or "Everyone"
    f = {"f_city": chosen["f_city"] or CITIES, "f_band": chosen["f_band"] or BANDS, "f_group": GROUP_NAMES[group], "f_weeks": weeks}
    if changed:  # say in words what the numbers on the page cover
        parts = [f"weeks of {week_name(weeks[0])} to {week_name(weeks[1])}", ", ".join(f["f_city"]) if chosen["f_city"] else "all cities",
                 ", ".join(BAND_NAMES[b].lower() for b in f["f_band"]) if chosen["f_band"] else "all day", *([] if group == "Everyone" else ["customers who pay ₹25" if group == "Pays ₹25" else "customers with free delivery"])]
        st.markdown(":orange-background[:material/filter_alt: Showing " + " · ".join(parts) + "]")
    w, p = where(f)
    if not q(f"select count(*) n from fct_order_margin where {w}", p).n[0]:
        st.warning("No orders match these filters. Night orders only exist from 28 Sep, so try a later period or clear the filters.")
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
.stApp { caret-color: transparent; } .stApp :is(input, textarea) { caret-color: #ff8a4c; }  /* no blinking cursor on plain text */
.block-container {padding-top: 3.2rem; max-width: 1280px;}
h1 {font-weight: 800; font-size: clamp(1.7rem, 3vw, 2.3rem) !important; letter-spacing: -0.02em;}
[data-testid="stMetric"] {border-radius: 14px;}
[data-testid="stMetricValue"] {font-weight: 700; white-space: normal;}
.zn-hero {background: radial-gradient(120% 160% at 92% 0%, #7a3d1e 0%, #3a261c 38%, #0f0d0c 78%); border: 1px solid #443a34;
  border-radius: 18px; padding: 28px 30px; margin: 4px 0 18px;}
.zn-hero b {color: #ff8a4c;}
.zn-hero .zn-big {font-family: Archivo, sans-serif; font-size: clamp(1.3rem, 2.4vw, 1.9rem); font-weight: 800; margin: 0 0 10px; line-height: 1.25; max-width: 30ch;}
.zn-hero .zn-small {color: #d9cec5; max-width: 70ch;}
/* The menu stays open on computers. On phones it still needs its close button. */
@media (min-width: 768px) {[data-testid="stSidebarCollapseButton"] {display: none;}}
</style>
"""


def setup(title: str):
    st.set_page_config(page_title=f"{title} · Zippto Night Owl", page_icon=":material/dark_mode:", layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)
    st.title(title)


def hero(big: str, small: str = ""):
    st.markdown(f'<div class="zn-hero"><div class="zn-big">{big}</div><div class="zn-small">{small}</div></div>', unsafe_allow_html=True)


WORDS = {"aov": "Average order", "gmv": "GMV", "cm": "Margin", "p": "p-value", "on_time": "On time", "id": "ID", "ist": "(IST)", "sql": "SQL",
         "diff": "Difference", "rel_lift": "Lift", "ci_low": "Low (95%)", "ci_high": "High (95%)", "cuped_ci_low": "Adjusted low",
         "cuped_ci_high": "Adjusted high", "holdout_mape": "Error on last 14 days", "profit_8wk": "Profit, 8 weeks"}


def pretty(name: str) -> str:
    if name in WORDS:
        return WORDS[name]
    text = " ".join(WORDS.get(w, w) if w in ("gmv", "id", "ist") else w for w in str(name).split("_"))
    return text[:1].upper() + text[1:]


def table(data):
    """A table with readable column names instead of database ones."""
    cols = (data.data if hasattr(data, "data") else data).columns
    st.dataframe(data, hide_index=True, width="stretch", column_config={c: st.column_config.Column(pretty(c)) for c in cols})
