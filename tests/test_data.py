"""Data tests: cleaning, margin arithmetic and report numbers all reconcile."""
import json
import pytest
from conftest import ROOT, one


def test_raw_row_count(db):
    assert one(db, "select count(*) from raw_orders") == 340_249


def test_issue_log_chains(db):
    """Every row is accounted for: each step starts where the previous one ended."""
    log = db.execute("select rows_before, rows_after from dq_issue_log order by step").fetchall()
    assert log[0][0] == 340_249
    for (b1, a1), (b2, a2) in zip(log, log[1:]):
        assert a1 == b2


@pytest.mark.parametrize("check", [
    "select count(*) from stg_orders group by order_id having count(*) > 1",
])
def test_no_duplicate_orders(db, check):
    assert db.execute(check).fetchall() == []


def test_cities_clean(db):
    assert {r[0] for r in db.execute("select distinct city from stg_orders").fetchall()} == \
        {"Bengaluru", "Mumbai", "Gurugram", "Hyderabad"}


def test_no_test_orders_left(db):
    assert one(db, "select count(*) from stg_orders where customer_id = 'C_TEST_QA'") == 0


def test_integrity_checks_all_zero(db):
    bad = db.execute("select check_name, rows_found from dq_integrity_checks where rows_found <> 0").fetchall()
    assert bad == []


def test_no_night_orders_before_launch_or_at_day_stores(db):
    assert one(db, "select count(*) from int_orders where is_night and not is_post_launch") == 0


def test_margin_identity(db):
    gap = one(db, """select max(abs(contribution_margin - (0.22 * (gmv - discount - refund_amount) + delivery_fee
                                     - rider_cost - packaging_cost - store_cost_share))) from fct_order_margin""")
    assert gap < 1e-6


def test_store_cost_fully_allocated(db):
    allocated = one(db, "select sum(store_cost_share) from fct_order_margin")
    nights_with_orders = one(db, "select count(*) from fct_store_night where orders > 0")
    assert allocated == pytest.approx(2300 * nights_with_orders)


def test_store_night_profit_matches_orders(db):
    a = one(db, "select sum(night_profit) from fct_store_night")
    b = one(db, "select sum(contribution_margin) from fct_order_margin where is_night")
    assert a == pytest.approx(b, abs=1)  # holds because every store-night has orders


def test_rider_cost_by_hour(db):
    assert one(db, "select count(*) from fct_order_margin where is_night and rider_cost <> 58") == 0


def test_one_order_by_hand(db):
    """Walk a single order through the margin build-up by hand (walkthrough example)."""
    r = db.execute("""select gmv, discount, refund_amount, delivery_fee, rider_cost, store_cost_share, contribution_margin
                      from fct_order_margin where is_night and was_refunded order by order_id limit 1""").fetchall()[0]
    gmv, disc, ref, fee, rider, store, cm = r
    assert cm == pytest.approx(0.22 * (gmv - disc - ref) + fee - rider - 7 - store)


def test_report_numbers_match_database(db):
    m = json.loads((ROOT / "outputs" / "metrics.json").read_text())
    assert m["unit_economics"]["night"]["cm"] == pytest.approx(
        one(db, "select avg(contribution_margin) from fct_order_margin where is_night"))
    assert m["unit_economics"]["night_profit_8wk"] == pytest.approx(
        one(db, "select sum(night_profit) from fct_store_night"))
    assert m["experiment"]["n_treatment"] + m["experiment"]["n_control"] == 42_000


def test_chat_sql_guard():
    from chat import safe_sql
    assert safe_sql("select 1").startswith("select * from (select 1)")
    for bad in ["drop table x", "select 1; delete from x", "copy x to 'f.csv'", "select * from read_csv('x')"]:
        with pytest.raises(ValueError):
            safe_sql(bad)
