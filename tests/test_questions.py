"""The 12 business answers. Expected values were worked out separately in pandas from the raw files."""
import json
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[1]
WANT = {
    1: [{"delivered_orders": 316981}],
    2: [{"city": "Bengaluru", "net_gmv": 32123772}, {"city": "Mumbai", "net_gmv": 29164027}, {"city": "Gurugram", "net_gmv": 17017373}, {"city": "Hyderabad", "net_gmv": 16815853}],
    3: [{"night_share_pct": 16.89}],
    4: [{"period": "night", "aov": 475.08}, {"period": "day", "aov": 575.30}],
    5: [{"period": "night", "on_time_pct": 80.31}, {"period": "day", "on_time_pct": 66.58}],
    6: [{"period": "night", "margin_per_order": -21.52}, {"period": "day", "margin_per_order": 97.17}],
    7: [{"city": "Hyderabad", "margin_per_order": -52.14}],
    8: [{"night_customers": 8968, "night_repeat_rate_pct": 85.72}],
    9: [{"period": "night", "refund_rate_pct": 2.72}, {"period": "day", "refund_rate_pct": 1.81}],
    10: [{"duplicates_removed": 3685, "duplicates_in_raw_file": 3702}],
    11: [{"utc_rows": 102224, "ends_in_z": 102224}],
    12: [{"experiment_group": "control", "night_orders_per_user": 0.6501}, {"experiment_group": "free_delivery", "night_orders_per_user": 0.7467, "lift_pct": 14.85}],
}


@pytest.mark.parametrize("number", WANT)
def test_answer(number):
    with duckdb.connect(str(ROOT / "zippto.duckdb"), read_only=True) as con:
        got = con.execute((ROOT / f"sql/04_questions/q{number:02d}.sql").read_text(encoding="utf-8")).df().to_dict("records")
    for row, want in zip(got, WANT[number]):
        for key, value in want.items():
            assert row[key] == (value if isinstance(value, str) else pytest.approx(value, abs=0.006))


def test_every_question_is_in_the_report():
    questions = json.loads((ROOT / "sql/04_questions/questions.json").read_text(encoding="utf-8"))["questions"]
    report = (ROOT / "report/report.md").read_text(encoding="utf-8")
    assert len(questions) == 12 and "pending" not in (ROOT / "outputs/questions_answers.md").read_text(encoding="utf-8")
    assert all(q["question"] in report for q in questions)
