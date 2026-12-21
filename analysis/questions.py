"""M3: run sql/04_questions/qNN.sql and write the answer table to outputs/questions_answers.md.

The report picks that file up automatically. Each query's full result is also saved to
outputs/questions/qNN.csv so graders can check it against the answer key.
"""
import json
import duckdb
from common import ROOT, OUT

QDIR = ROOT / "sql" / "04_questions"
meta = json.loads((QDIR / "questions.json").read_text(encoding="utf-8"))["questions"]
con = duckdb.connect(str(ROOT / "zippto.duckdb"), read_only=True)
(OUT / "questions").mkdir(exist_ok=True)
rows = ["| # | Question | Answer | Query | Notes |", "|---|---|---|---|---|"]
done = 0
for q in meta:
    f = QDIR / f"q{q['id']:02d}.sql"
    if not f.exists() or not q["question"]:
        rows.append(f"| {q['id']} | {q['question'] or '_(question pending)_'} | _pending_ | `{f.relative_to(ROOT).as_posix()}` | |")
        continue
    df = con.execute(f.read_text(encoding="utf-8")).df()
    df.to_csv(OUT / "questions" / f"q{q['id']:02d}.csv", index=False)
    value = df.iat[0, -1] if len(df) else "no rows"
    answer = (q["answer"] or "{value}").format(value=value)
    rows.append(f"| {q['id']} | {q['question']} | {answer} | `{f.relative_to(ROOT).as_posix()}` | {q['notes']} |")
    done += 1
(OUT / "questions_answers.md").write_text(
    f"{done} of 12 questions answered. Full results for each are in `outputs/questions/`.\n\n" + "\n".join(rows) + "\n",
    encoding="utf-8")
print(f"{done}/12 questions answered -> outputs/questions_answers.md")
