"""Import the per-task questionnaire export. Rule 0 comes first: a row without all five required consent
boxes ticked is dropped, and an export missing any of those five columns is refused. Box 6 (share6) is kept
as a sharing flag only and never removes a row. Then: attention check, speeders, exact duplicates (dropped)
and straight-lining (flagged). Every exclusion is logged with its reason.

Run:    python 04_src/09_import_survey.py
Input:  02_data/human/survey_export.csv (real, PRIVATE) or survey_export_demo.csv (demo)
Output: 02_data/interim/survey_clean.csv, 05_experiments/logs/survey_exclusions.csv
"""
import statistics

from common import ROOT, cfg, path, read_csv, write_csv, say, done, is_demo, fail

REQUIRED = ["consent1", "consent2", "consent3", "consent4", "consent5"]


def load_codebook():
    return {r["name"]: r for r in read_csv(ROOT / "07_docs" / "instruments" / "codebook.csv")}


def clean(rows: list[dict], codebook: dict):
    if not rows:
        return [], []
    missing = [k for k in REQUIRED if k not in rows[0]]
    if missing:
        fail(f"The export is missing required consent columns {missing}. Fix the survey export, then rerun.")
    likert = [k for k, v in codebook.items() if v["type"] == "likert5" and not v["attention_key"]]
    att = {k: int(v["attention_key"]) for k, v in codebook.items() if v["attention_key"]}
    kept, excl = [], []
    for i, r in enumerate(rows):
        if not all(str(r[k]).strip() == "1" for k in REQUIRED):
            excl.append({"row": i, "reason": "rule 0: a required consent box is not ticked"})
            continue
        kept.append(dict(r, _row=i))
    k2 = []
    for r in kept:
        if any(str(r.get(k, "")).strip() not in ("", str(v)) for k, v in att.items()):  # asked once per session: blank elsewhere
            excl.append({"row": r["_row"], "reason": "attention check failed"})
            continue
        k2.append(r)
    durs = [float(r["duration_s"]) for r in k2 if r.get("duration_s")]
    floor = statistics.median(durs) / 3 if durs else 0
    k3, seen = [], set()
    for r in k2:
        if r.get("duration_s") and float(r["duration_s"]) < floor:
            excl.append({"row": r["_row"], "reason": f"speeder: under a third of the median time ({floor:.0f} s)"})
            continue
        sig = tuple((k, v) for k, v in r.items() if k != "_row")
        if sig in seen:
            excl.append({"row": r["_row"], "reason": "exact duplicate row"})
            continue
        seen.add(sig)
        r["flag_straightline"] = int(len({r[k] for k in likert if k in r}) == 1)
        r["share6"] = int(str(r.get("share6", "0")).strip() == "1")
        k3.append(r)
    for r in k3:
        r.pop("_row", None)
    return k3, excl


def main() -> None:
    c = cfg()
    f = path(c, "human") / ("survey_export_demo.csv" if is_demo(c) else "survey_export.csv")
    if not f.exists():
        say(f"  No survey export yet ({f.name}). Skipped.")
        done("python 04_src/10_import_station.py")
        return
    kept, excl = clean(read_csv(f), load_codebook())
    write_csv(path(c, "interim") / "survey_clean.csv", kept)
    write_csv(path(c, "logs") / "survey_exclusions.csv", excl)
    say(f"  {len(kept)} rows kept, {len(excl)} excluded (reasons in survey_exclusions.csv).")
    done("python 04_src/10_import_station.py")


if __name__ == "__main__":
    main()
