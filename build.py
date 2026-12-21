"""Rebuild everything from the raw CSVs: python build.py

Runs every SQL file under sql/ in folder + file-name order into zippto.duckdb,
then exports the tables the dashboard needs to app/data/*.parquet.
"""
from pathlib import Path
import time
import duckdb

ROOT = Path(__file__).parent
DB = ROOT / "zippto.duckdb"
EXPORTS = ["fct_order_margin", "fct_store_night", "dq_issue_log", "dq_integrity_checks",
           "mart_margin_by_band_city", "mart_night_margin_by_group", "mart_store_night_summary",
           "stg_stores", "raw_rider_cost"]


def main() -> None:
    con = duckdb.connect(str(DB))
    for f in sorted((ROOT / "sql").glob("*/*.sql")):
        t = time.time()
        con.execute(f.read_text(encoding="utf-8"))
        print(f"ran {f.relative_to(ROOT)}  ({time.time() - t:.1f}s)")
    out = ROOT / "app" / "data"
    out.mkdir(parents=True, exist_ok=True)
    for t in EXPORTS:
        con.execute(f"copy {t} to '{(out / (t + '.parquet')).as_posix()}' (format parquet)")
    print("exported", len(EXPORTS), "tables to app/data/")
    con.close()


if __name__ == "__main__":
    main()
