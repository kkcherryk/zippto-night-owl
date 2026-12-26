"""The front page must quote the same numbers as the analysis."""
import json
import math
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
UE = json.loads((ROOT / "outputs/metrics.json").read_text())["unit_economics"]
Z = {k: float(v) for k, v in re.findall(r"^  (\w+): ([\d.]+),$", (ROOT / "web/calc.js").read_text(encoding="utf-8"), re.M)}
HTML = (ROOT / "web/index.html").read_text(encoding="utf-8")


def test_defaults_match_analysis():
    n = UE["night"]
    assert Z["orders"] == round(UE["avg_orders_per_store_night"])
    assert Z["orderValue"] == round(n["gmv"])
    assert Z["discounts"] == round(n["discount"] + n["refund"])
    assert (Z["rider"], Z["packaging"]) == (n["rider"], n["packaging"])


def test_break_even_and_loss_on_page():
    per_order = Z["marginPct"] / 100 * (Z["orderValue"] - Z["discounts"]) + Z["fee"] - Z["rider"] - Z["packaging"]
    need = math.ceil(Z["storeCost"] / per_order)
    assert need == math.ceil(UE["breakeven_orders_control"])
    assert f"of the {need} orders this store needs" in HTML
    assert f"loses ₹{abs(UE['night']['cm']):.0f}" in HTML


def test_charts_match_analysis():
    cities = re.findall(r'data-city="(\w+)" data-orders="(\d+)"[^>]*><canvas.*?, (\d+) (above|short)</p><p class="lost">Lost ₹([\d.]+) lakh', HTML)
    assert len(cities) == 4
    for city, orders, gap, side, lost in cities:
        v = UE["city"][city]
        assert int(orders) == round(v["orders_per_night"])
        assert (int(gap) if side == "above" else -int(gap)) == int(orders) - 39
        assert lost == f"{-v['profit_8wk'] / 1e5:.2f}"
        assert f'data-orders="{orders}" data-city="{city}"' in HTML
    hours = [int(n) for n in re.findall(r"AM</span><b>(\d+)</b> orders", HTML)]
    assert hours == [round(UE["by_hour"][str(h)]["per_store_night"]) for h in range(4)]
    assert sum(hours) == Z["orders"]


def test_cost_sentence_matches_analysis():
    d, n = UE["day"], UE["night"]
    assert f"rider costs ₹{n['rider']:.0f} per order, against about ₹{d['rider']:.0f}" in HTML
    assert f"another ₹{n['store']:.0f} to every order" in HTML
    assert f"₹{n['gmv']:.0f} against ₹{d['gmv']:.0f} in the day" in HTML


def test_switch_results_match_analysis():
    shown = json.loads(re.search(r'id="scenarios">(.*?)</script>', HTML)[1])
    city = UE["city"]
    assert shown == {
        "now": round(UE["night_profit_8wk"]),
        "fee": round(UE["scenario_all_pay_fee_profit_8wk"]),
        "close": round(city["Bengaluru"]["profit_8wk"] + city["Mumbai"]["profit_8wk"]),
        "both": round(UE["scenario_blr_mum_fee_profit_8wk"]),
    }
    exp = json.loads((ROOT / "outputs/metrics.json").read_text())["experiment"]
    assert f"{exp['weekly_rel_lift_first']:.0%} in week 1 and {abs(exp['weekly_rel_lift_last']):.0%} by week 8" in HTML


def test_receipts_match_analysis():
    for cls, part, total in (("day", "day", "₹95"), ("night-order", "night", "−₹24")):
        v = UE[part]
        money = lambda x: ("−" if round(x) < 0 else "") + f"₹{abs(x):.0f}"
        text = re.search(rf'class="receipt {cls}">(.*?)</article>', HTML)[1]
        want = [v["gmv"], v["goods_margin"], v["fee"], -v["rider"], -v["packaging"], -v["store"]]
        assert re.findall(r"<dd>(.*?)</dd>", text) == [money(x) for x in want]
        assert f"<b>{money(v['cm'])}</b>" in text and money(v["cm"]) == total


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node to run sky.js")
def test_sky_follows_the_clock():
    """Season and time of day must match the visitor's date, or the page would show snow in July."""
    want = {
        "2026-12-26T23:30": ["winter", "night"], "2026-01-10T13:00": ["winter", "day"], "2026-04-10T15:00": ["spring", "day"],
        "2026-07-01T02:00": ["summer", "night"], "2026-10-10T06:30": ["autumn", "dawn"], "2026-10-10T17:45": ["autumn", "dusk"],
    }
    code = (
        "import { readFileSync } from 'fs';"
        "const m = await import('data:text/javascript,' + encodeURIComponent(readFileSync('sky.js', 'utf8')));"
        f"const out = {{}}; for (const d of {json.dumps(list(want))}) {{ const s = m.opening(new Date(d)); out[d] = [s.season, s.phase]; }}"
        "console.log(JSON.stringify(out));"
    )
    run = subprocess.run(["node", "--input-type=module", "-e", code], cwd=ROOT / "web", capture_output=True, text=True, check=True, timeout=30)
    assert json.loads(run.stdout) == want


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node to run sky.js")
def test_day_and_night_loop():
    """30 seconds of day, 15 of sunset, 30 of night, 15 of sunrise, with no jumps in brightness."""
    code = (
        "import { readFileSync } from 'fs';"
        "const m = await import('data:text/javascript,' + encodeURIComponent(readFileSync('sky.js', 'utf8')));"
        "console.log(JSON.stringify(Array.from({ length: 901 }, (_, i) => m.skyAt(i / 10))));"
    )
    run = subprocess.run(["node", "--input-type=module", "-e", code], cwd=ROOT / "web", capture_output=True, text=True, check=True, timeout=30)
    sky = json.loads(run.stdout)
    phases = [s["phase"] for s in sky[:900]]
    assert {p: phases.count(p) / 10 for p in set(phases)} == {"day": 30, "dusk": 15, "night": 30, "dawn": 15}
    assert all(s["day"] == (1 if s["phase"] == "day" else 0) for s in sky if s["phase"] in ("day", "night"))
    assert max(abs(a["day"] - b["day"]) for a, b in zip(sky, sky[1:])) < 0.02
    assert max(abs(a["arc"] - b["arc"]) for a, b in zip(sky, sky[1:])) < 0.03


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node to run streets.js")
def test_vehicles_never_touch():
    """Drive the cars and more scooters than the page ever sends for 20 minutes: no overlaps, nobody stuck."""
    code = r"""
import { readFileSync } from 'fs';
const m = await import('data:text/javascript,' + encodeURIComponent(readFileSync('streets.js', 'utf8')));
let seed = 5; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
const s = m.createStreets(), width = { car: .42, suv: .45, van: .44, truck: .5 }, long = { car: .92, suv: .94, van: 1.01, truck: 1.33 };
const cars = m.LAPS.map(({ kind, nodes }) => Object.assign(s.add({ nodes, round: true, half: long[kind] / 2, top: kind === 'truck' ? 1.6 : 2 }), { w: width[kind], name: kind }));
const homes = []; for (let x = -8; x <= 8; x += 4) for (let z = -8; z <= 8; z += 4) if ((x || z) && m.reachable([x, z]) && !(x === -8 && z === -8)) homes.push([x, z]);
const corners = (v) => { const { x, z, turn } = s.pose(v), f = [Math.sin(turn), Math.cos(turn)], r = [f[1], -f[0]], h = v.half - .02, w = v.w / 2;
  return { f, r, pts: [[1, 1], [1, -1], [-1, -1], [-1, 1]].map(([a, b]) => [x + f[0] * h * a + r[0] * w * b, z + f[1] * h * a + r[1] * w * b]) }; };
const touch = (a, b) => [a.f, a.r, b.f, b.r].every(([x, z]) => { const p = a.pts.map((c) => c[0] * x + c[1] * z), q = b.pts.map((c) => c[0] * x + c[1] * z); return Math.max(...p) > Math.min(...q) && Math.max(...q) > Math.min(...p); });
let hits = 0, first = null, delivered = 0, longest = 0, sent = 0, jump = 0; const was = new Map();
for (let i = 0; i < 20 * 60 * 30; i++) {
  if (i % 24 === 0) { const v = s.add({ nodes: m.toHome(homes[Math.floor(rnd() * homes.length)]), half: .4, top: 3.4 }); if (v) { v.w = .28; v.name = 'scooter'; sent++; } }
  s.step(1 / 30);
  s.fleet.filter((v) => v.done).forEach((v) => { s.remove(v); delivered++; });
  const c = s.fleet.map(corners);
  s.fleet.forEach((v, k) => { longest = Math.max(longest, v.wait); const p = s.pose(v), o = was.get(v); if (o) jump = Math.max(jump, Math.hypot(p.x - o.x, p.z - o.z)); was.set(v, p);
    for (let j = 0; j < k; j++) if (touch(c[k], c[j])) { hits++; first ??= [i / 30, v.name, s.pose(v), s.fleet[j].name, s.pose(s.fleet[j])]; } });
}
console.log(JSON.stringify({ hits, first, sent, delivered, longest, jump }));
"""
    run = subprocess.run(["node", "--input-type=module", "-e", code], cwd=ROOT / "web", capture_output=True, text=True, check=True, timeout=90)
    got = json.loads(run.stdout); print(got)
    assert got["hits"] == 0, got["first"]
    assert got["sent"] - got["delivered"] < 25 and got["delivered"] > 700
    assert got["longest"] < 25 and got["jump"] < 0.2


def test_website_and_dashboard_are_one_app():
    home, page = ((ROOT / f).read_text(encoding="utf-8") for f in ("app/Home.py", "app/views/website.py"))
    frame = (ROOT / "app/website_frame.py").read_text(encoding="utf-8")
    assert 'st.Page("views/website.py"' in home and "default=True" in home and 'url_path="dashboard"' in home
    assert 'parents[1] / "web"' in frame and 'st.switch_page("views/0_Overview.py")' in page
    assert 'dashboardUrl = "https://zippto-nightowl-kkcherryk.streamlit.app/dashboard"' in (ROOT / "web/config.js").read_text(encoding="utf-8")


def test_trees_are_instanced_with_cut_out_leaves():
    code = (ROOT / "web/trees.js").read_text(encoding="utf-8")
    assert code.count("new THREE.InstancedMesh(") == 2 and "alphaTest: CUT" in code
    assert "createTrees(" in (ROOT / "web/city.js").read_text(encoding="utf-8")
