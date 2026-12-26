"""Every dashboard page renders without an exception (Streamlit AppTest, no browser needed)."""
from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app"
PAGES = [APP / "Home.py"] + sorted((APP / "views").glob("*.py"))


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.stem)
def test_page_runs(page, monkeypatch):
    monkeypatch.syspath_prepend(str(APP))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    at = AppTest.from_file(str(page), default_timeout=120).run()
    assert not at.exception, [e.value for e in at.exception]


def overview(monkeypatch):
    monkeypatch.syspath_prepend(str(APP))
    return AppTest.from_file(str(APP / "views/0_Overview.py"), default_timeout=120).run()


def test_filters_change_the_numbers_and_clear(monkeypatch):
    at = overview(monkeypatch)
    everything = at.metric[0].value
    at.selectbox(key="f_period").set_value("Since night delivery started").run()
    assert at.metric[0].value == "173,726"  # the same count as business question 3
    at.button_group(key="f_band").set_value(["1 Night (00-04)"]).run()
    assert at.metric[0].value == "29,343" and at.metric[2].value == "₹475"
    [b for b in at.button if b.label == "Clear filters"][0].click().run()
    assert at.metric[0].value == everything == "316,981"


def test_impossible_filters_explain_themselves(monkeypatch):
    at = overview(monkeypatch)
    at.selectbox(key="f_period").set_value("Before night delivery").run()
    at.button_group(key="f_band").set_value(["1 Night (00-04)"]).run()
    assert not at.exception and "No orders match" in at.warning[0].value
