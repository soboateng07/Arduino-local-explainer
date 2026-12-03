"""Turn every result CSV into a Markdown table for the manuscript, and write the in-text numbers file.
Nothing is typed by hand: each number in the paper must come from here. Demo tables carry a watermark.

Run:    python 04_src/14_tables_from_logs.py
Output: 06_results/tables/*.md and 06_results/tables/numbers_in_text.json
"""
import json

from common import cfg, path, read_csv, say, done, is_demo, WATERMARK

TITLES = {
    "table1_rebuild": "Table 1. Rebuild of the baseline pipeline on the six C tasks (fix compiles, runs and prints the expected output)",
    "table2_ladder": "Table 2. Offline benchmark ladder on the held-out test sketches (main model minus each rung, paired bootstrap, Holm)",
    "table3_trial": "Table 3. Trial: time ratios to a working fix (Weibull AFT, student cluster bootstrap, Holm), classed against the margin",
    "table3_supporting": "Table 3b. Supporting models (mixed model on log time, GEE for fix rate and help calls)",
    "table4_cost_decision": "Table 4. Cost and enable decision per error category",
}


def to_md(rows: list[dict]) -> str:
    if not rows:
        return "(empty)\n"
    keys = list(rows[0].keys())
    lines = ["| " + " | ".join(keys) + " |", "|" + "---|" * len(keys)]
    for r in rows:
        lines.append("| " + " | ".join(str(r.get(k, "")) for k in keys) + " |")
    return "\n".join(lines) + "\n"


def main() -> None:
    c = cfg()
    t = path(c, "tables")
    numbers = {}
    for name, title in TITLES.items():
        f = t / f"{name}.csv"
        if not f.exists():
            say(f"  skipped {name} (not made yet)")
            continue
        rows = read_csv(f)
        head = (f"**{WATERMARK}**\n\n" if is_demo(c) else "") + f"{title}\n\n"
        (t / f"{name}.md").write_text(head + to_md(rows), encoding="utf-8")
        numbers[name] = rows
    for extra in ("offline_summary", "trial_summary", "positive_control"):
        f = path(c, "logs") / f"{extra}.json"
        if f.exists():
            numbers[extra] = json.loads(f.read_text(encoding="utf-8"))
    numbers["_watermark"] = WATERMARK if is_demo(c) else "REAL RUN"
    (t / "numbers_in_text.json").write_text(json.dumps(numbers, indent=2), encoding="utf-8")
    say(f"  {len([k for k in numbers if not k.startswith('_')])} result files rendered.")
    done("python 04_src/15_figures.py")


if __name__ == "__main__":
    main()
