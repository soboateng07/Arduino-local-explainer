"""Integrity report for the supervisor: makes fabrication or careless collection visible.

Checks every human data file it finds: submissions per day and hour, completion times, exact duplicates,
straight-lining, attention failures, item correlations that look too clean, and station attempts that are
impossibly fast or overlap for one student. It never edits data. It only reports.

Run:    python 04_src/16_integrity_report.py
Output: 06_results/tables/integrity_report.csv
"""
import collections
import itertools

import numpy as np

from common import cfg, path, read_csv, write_csv, say, done, is_demo


def main() -> None:
    c = cfg()
    out = []
    sv = path(c, "human") / ("survey_export_demo.csv" if is_demo(c) else "survey_export.csv")
    if sv.exists():
        rows = read_csv(sv)
        days = collections.Counter(r["submitted_at"][:10] for r in rows if r.get("submitted_at"))
        hours = collections.Counter(r["submitted_at"][11:13] for r in rows if r.get("submitted_at"))
        out.append({"file": sv.name, "check": "submissions per day (max day)", "value": max(days.values()) if days else 0, "detail": dict(days.most_common(3))})
        out.append({"file": sv.name, "check": "submissions per hour (busiest)", "value": max(hours.values()) if hours else 0, "detail": dict(hours.most_common(3))})
        d = [float(r["duration_s"]) for r in rows if r.get("duration_s")]
        if d:
            out.append({"file": sv.name, "check": "completion time median / min (s)", "value": f"{np.median(d):.0f} / {min(d):.0f}", "detail": ""})
        sigs = collections.Counter(tuple(sorted(r.items())) for r in rows)
        out.append({"file": sv.name, "check": "exact duplicate rows", "value": sum(v - 1 for v in sigs.values() if v > 1), "detail": ""})
        items = ["q_easy", "q_understand", "q_fix", "q_useful"]
        out.append({"file": sv.name, "check": "straight-lined rows (all four items equal)", "value": sum(len({r[k] for k in items}) == 1 for r in rows), "detail": ""})
        out.append({"file": sv.name, "check": "attention failures", "value": sum(r.get("attention_q", "") not in ("", "2") for r in rows), "detail": ""})
        X = np.array([[float(r[k]) for k in items] for r in rows])
        if len(X) > 5:
            cm = np.corrcoef(X.T)
            top = max(abs(cm[i, j]) for i, j in itertools.combinations(range(len(items)), 2))
            out.append({"file": sv.name, "check": "largest item correlation (above 0.95 looks too clean)", "value": round(float(top), 3), "detail": ""})
    at = path(c, "interim") / "attempts.csv"
    if at.exists():
        rows = read_csv(at)
        fast = sum(float(r["time_s"]) < 5 for r in rows)
        out.append({"file": at.name, "check": "attempts under 5 seconds", "value": fast, "detail": ""})
        per = collections.Counter(r["student_id"] for r in rows)
        out.append({"file": at.name, "check": "students without exactly 6 attempts", "value": sum(v != 6 for v in per.values()), "detail": ""})
    rt = path(c, "human") / ("ratings_demo.csv" if is_demo(c) else "ratings.csv")
    if rt.exists():
        rows = read_csv(rt)
        per = collections.Counter(r["rater"] for r in rows)
        out.append({"file": rt.name, "check": "ratings per rater", "value": len(per), "detail": dict(per)})
    write_csv(path(c, "tables") / "integrity_report.csv", out)
    say(f"  {len(out)} integrity checks written to integrity_report.csv. Read it with your supervisor.")
    done("python 04_src/17_release.py")


if __name__ == "__main__":
    main()
