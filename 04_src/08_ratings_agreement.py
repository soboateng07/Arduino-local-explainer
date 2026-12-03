"""IR5: agreement between instructor raters first, then mean ratings per rung (never the other way round).

Reads the rater sheet export (real: 02_data/human/ratings.csv, PRIVATE; demo: ratings_demo.csv).
Columns: output_id, rater, fix_correct, cause_correct, unsafe_or_misleading, clarity_1to5.
Run:    python 04_src/08_ratings_agreement.py
Output: 06_results/tables/table_ratings.csv
"""
from collections import defaultdict

import stats
from common import cfg, path, read_csv, write_csv, say, done, is_demo

FIELDS = {"fix_correct": "nominal", "cause_correct": "nominal", "unsafe_or_misleading": "nominal", "clarity_1to5": "interval"}


def main() -> None:
    c = cfg()
    f = path(c, "human") / ("ratings_demo.csv" if is_demo(c) else "ratings.csv")
    if not f.exists():
        say(f"  No rating file yet ({f.name}). Skipped.")
        done("python 04_src/09_import_survey.py")
        return
    rows = read_csv(f)
    out = []
    for field, level in FIELDS.items():
        units = defaultdict(list)
        for r in rows:
            if r[field] != "":
                units[r["output_id"]].append(float(r[field]))
        a = stats.krippendorff_alpha(units, level)
        out.append({"measure": field, "level": level, "krippendorff_alpha": round(a, 3), "units": len(units),
                    "agreement_ok (alpha >= 0.667, CHECK rule)": a >= 0.667})
    by = defaultdict(lambda: defaultdict(list))
    for r in rows:
        rung = r["output_id"].split("|")[1]
        for field in FIELDS:
            if r[field] != "":
                by[rung][field].append(float(r[field]))
    for rung, d in sorted(by.items()):
        out.append({"measure": f"mean ratings: {rung}", "level": "",
                    "krippendorff_alpha": "", "units": len(d["fix_correct"]) // 2,
                    "agreement_ok (alpha >= 0.667, CHECK rule)": "; ".join(f"{k}={sum(v) / len(v):.2f}" for k, v in d.items()).replace(";", ",")})
    write_csv(path(c, "tables") / "table_ratings.csv", out)
    say("  Agreement: " + ", ".join(f"{r['measure']} {r['krippendorff_alpha']}" for r in out[:4]))
    done("python 04_src/09_import_survey.py")


if __name__ == "__main__":
    main()
