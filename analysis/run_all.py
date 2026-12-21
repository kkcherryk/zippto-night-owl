"""Run every analysis step in order, then render the report: python analysis/run_all.py"""
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
for step in ["unit_economics", "experiment", "forecast", "questions"]:
    print(f"\n=== {step} ===")
    runpy.run_path(str(HERE / f"{step}.py"), run_name="__main__")
print("\n=== report ===")
runpy.run_path(str(HERE.parent / "report" / "build_report.py"), run_name="__main__")
