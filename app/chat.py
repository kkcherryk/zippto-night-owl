"""Text-to-SQL for the 'Ask the data' page. Read-only, SELECT-only, row-limited."""
from __future__ import annotations
import os
import re
import pandas as pd

MODEL = "claude-sonnet-5-5"

SCHEMA = """
DuckDB views (all times IST, cleaned data):

fct_order_margin: one row per DELIVERED order, 3 Aug-22 Nov 2026
  order_id, customer_id, store_id, rider_id, city ('Bengaluru','Mumbai','Gurugram','Hyderabad'),
  created_at_ist TIMESTAMP, order_date DATE, week_no INT (1 = week of 3 Aug; 9 = launch week of 28 Sep),
  hour_ist INT, is_night BOOL (00:00-04:00), hour_band TEXT ('1 Night (00-04)','2 Morning (04-11)',
  '3 Afternoon (11-17)','4 Evening (17-22)','5 Late (22-24)'), is_post_launch BOOL,
  experiment_group ('control' pays Rs 25 at night, 'free_delivery' pays Rs 0 at night; day fee Rs 15 for all),
  gmv, discount, refund_amount, was_refunded BOOL, delivery_fee, promo_code, promised_minutes, delivered_minutes,
  on_time BOOL, net_goods_value, goods_margin, net_revenue, rider_cost, packaging_cost,
  contribution_pre_store (margin before night store cost), store_cost_share, contribution_margin (fully loaded)
fct_store_night: store_id, city, night_date, post_week_no, orders, gmv, net_revenue, contribution_pre_store,
  store_cost (2300), night_profit
stg_stores: store_id, city, night_enabled
dq_issue_log: step, issue, rows_affected, fix, rows_before, rows_after
"""

SYSTEM = f"""You turn questions about Zippto's late-night delivery data into ONE DuckDB SQL query.
{SCHEMA}
Rules: output only the SQL inside ```sql``` fences. A single SELECT (or WITH ... SELECT). Never modify data.
Use contribution_margin for "margin"/"profit per order" unless the user says before store cost.
If the question cannot be answered from these tables, output exactly: CANNOT_ANSWER"""

PRESETS = {
    "Margin per order, night vs day, by city":
        "select city, case when is_night then 'Night' else 'Day' end part, count(*) orders, "
        "round(avg(contribution_margin),1) margin_per_order from fct_order_margin where is_post_launch "
        "group by all order by city, part",
    "Which night stores lose the most money?":
        "select store_id, city, round(avg(orders),1) orders_per_night, round(sum(night_profit)) profit_8wk "
        "from fct_store_night group by all order by profit_8wk",
    "Night orders per week by experiment group":
        "select week_no, experiment_group, count(*) night_orders from fct_order_margin where is_night "
        "group by all order by week_no, experiment_group",
    "On-time % by hour":
        "select hour_ist, round(100*avg(case when on_time then 1 else 0 end),1) on_time_pct, count(*) orders "
        "from fct_order_margin group by 1 order by 1",
    "Top 10 customers by night GMV":
        "select customer_id, count(*) night_orders, round(sum(gmv)) night_gmv from fct_order_margin "
        "where is_night group by 1 order by night_gmv desc limit 10",
}

_FORBIDDEN = re.compile(r"\b(insert|update|delete|drop|create|alter|attach|copy|pragma|install|load|export|call|set)\b", re.I)


def safe_sql(sql: str) -> str:
    sql = sql.strip().rstrip(";").strip()
    if ";" in sql:
        raise ValueError("Only one statement is allowed.")
    if not re.match(r"^(select|with)\b", sql, re.I):
        raise ValueError("Only SELECT queries are allowed.")
    if _FORBIDDEN.search(sql) or re.search(r"read_(csv|parquet|json)|glob\(", sql, re.I):
        raise ValueError("That query uses a command that isn't allowed here.")
    return f"select * from ({sql}) limit 500"


def api_key() -> str | None:
    try:
        import streamlit as st
        if "ANTHROPIC_API_KEY" in st.secrets:
            return st.secrets["ANTHROPIC_API_KEY"]
    except Exception:
        pass
    return os.environ.get("ANTHROPIC_API_KEY")


def question_to_sql(question: str, key: str) -> str:
    import anthropic
    client = anthropic.Anthropic(api_key=key)
    msg = client.messages.create(model=MODEL, max_tokens=800, system=SYSTEM,
                                 messages=[{"role": "user", "content": question}])
    text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
    if "CANNOT_ANSWER" in text:
        raise ValueError("I can't answer that from this dataset.")
    m = re.search(r"```sql\s*(.*?)```", text, re.S | re.I)
    return (m.group(1) if m else text).strip()


def run(con, sql: str) -> pd.DataFrame:
    return con.execute(safe_sql(sql)).df()
