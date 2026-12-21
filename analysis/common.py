"""Shared helpers for the analysis scripts."""
from __future__ import annotations
import json
from pathlib import Path
import duckdb
import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
CHARTS = ROOT / "report" / "charts"
OUT.mkdir(exist_ok=True)
CHARTS.mkdir(parents=True, exist_ok=True)
RNG = np.random.default_rng(42)
METRICS_FILE = OUT / "metrics.json"


def con():
    return duckdb.connect(str(ROOT / "zippto.duckdb"), read_only=True)


def save_metrics(section: str, values: dict) -> None:
    """Merge numbers into outputs/metrics.json; the report template reads from here."""
    data = json.loads(METRICS_FILE.read_text()) if METRICS_FILE.exists() else {}
    data[section] = values
    METRICS_FILE.write_text(json.dumps(data, indent=2, default=float))


def welch(t: np.ndarray, c: np.ndarray) -> dict:
    """Difference in means (t - c) with Welch t-test and normal-approx 95% CI."""
    diff = t.mean() - c.mean()
    se = np.sqrt(t.var(ddof=1) / len(t) + c.var(ddof=1) / len(c))
    p = stats.ttest_ind(t, c, equal_var=False).pvalue
    return {"control": c.mean(), "treatment": t.mean(), "diff": diff,
            "ci_low": diff - 1.96 * se, "ci_high": diff + 1.96 * se, "p": p,
            "rel_lift": diff / c.mean() if c.mean() else np.nan}


def bootstrap_ci(t: np.ndarray, c: np.ndarray, n: int = 2000) -> tuple[float, float]:
    """Percentile bootstrap CI for the difference in means."""
    bt = t[RNG.integers(0, len(t), (n, len(t)))].mean(axis=1) if len(t) < 30000 else \
        np.array([t[RNG.integers(0, len(t), len(t))].mean() for _ in range(n)])
    bc = c[RNG.integers(0, len(c), (n, len(c)))].mean(axis=1) if len(c) < 30000 else \
        np.array([c[RNG.integers(0, len(c), len(c))].mean() for _ in range(n)])
    d = bt - bc
    return float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def two_prop(xt: int, nt: int, xc: int, nc: int) -> dict:
    pt, pc = xt / nt, xc / nc
    pool = (xt + xc) / (nt + nc)
    z = (pt - pc) / np.sqrt(pool * (1 - pool) * (1 / nt + 1 / nc))
    se = np.sqrt(pt * (1 - pt) / nt + pc * (1 - pc) / nc)
    return {"control": pc, "treatment": pt, "diff": pt - pc, "ci_low": pt - pc - 1.96 * se,
            "ci_high": pt - pc + 1.96 * se, "p": 2 * (1 - stats.norm.cdf(abs(z))),
            "rel_lift": (pt - pc) / pc}


def cuped(y: np.ndarray, x: np.ndarray) -> np.ndarray:
    """CUPED adjustment: y - theta (x - mean x), theta pooled over both groups."""
    theta = np.cov(y, x)[0, 1] / x.var(ddof=1)
    return y - theta * (x - x.mean())
