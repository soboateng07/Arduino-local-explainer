"""Make synthetic data for the demo only. Every file it writes is fake and marked as such.

It writes: demo expert messages, a demo station database (with a few beta rows that analysis must drop),
demo rater sheets and a demo survey export. A hidden truth (in the settings file, 'demo' block) lets you
see whether the pipeline recovers a planted effect. Delete all demo outputs before the real run.

Run:    python 04_src/make_demo_data.py
"""
import json
import math
import random

import numpy as np

from common import cfg, path, items, write_csv, say, done, fail
from latin_square import schedule
from station_db import connect
from llm_client import _first_diff_line


def main() -> None:
    c = cfg()
    if c["mode"] != "demo":
        fail("make_demo_data.py runs in demo mode only. Real data come from the stations and raters.")
    rng = np.random.default_rng(c["seeds"]["demo"])
    pyr = random.Random(c["seeds"]["demo"])

    # 1. demo expert messages (in the real study a lab instructor writes these before any model output)
    rows = []
    for split in ("dev", "test"):
        for it in items(c, split):
            ln, text = _first_diff_line(it["code"], it["fix_code"])
            if len(it["code"].splitlines()) > len(it["fix_code"].splitlines()):
                text = ""
            rows.append({"item": it["id"], "message": f"DEMO expert message for a {it['error_type']} error.", "fix_line": ln, "fix_text": text})
    write_csv(path(c, "expert") / "expert_messages.csv", rows)

    # 2. demo station database
    db = path(c, "station_db")
    if db.exists():
        db.unlink()
    con = connect(db)
    d = c["demo"]
    ratio = {"L2": 1.0, "MAIN": d["true_ratio_main"], "EXPERT": d["true_ratio_expert"]}
    cat_shift = {"B": 0.93, "I": 1.07}
    help_rate = {"L2": 0.35, "MAIN": 0.20, "EXPERT": 0.12}
    stu = {f"S{i + 1:03d}": rng.normal(0, 0.35) for i in range(c["study"]["n_students"])}
    task_eff = {f"T{i}": rng.normal(0, 0.25) for i in range(1, 7)}
    t0 = 1_780_000_000.0
    n = 0
    for r in schedule(c):
        r_cond = ratio[r["condition"]] * (cat_shift[r["category"]] if r["condition"] == "MAIN" else 1.0)
        logt = math.log(110) + stu[r["student_id"]] + task_eff[r["task_id"]] + math.log(r_cond) + rng.normal(0, 0.6)
        t = math.exp(logt)
        outcome = "fixed"
        if t > c["study"]["cap_s"]:
            t, outcome = c["study"]["cap_s"], "timeout"
        elif t > c["study"]["skip_after_s"] and pyr.random() < 0.4:
            t, outcome = pyr.uniform(c["study"]["skip_after_s"], t), "skipped"
        start = t0 + n * 700
        con.execute("INSERT INTO attempts VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (f"A{n:05d}", r["student_id"], r["task_id"], r["category"], r["condition"], r["position"], "measure",
                     start, start + t, outcome, int(rng.poisson(2 + t / 120)), int(rng.poisson(help_rate[r["condition"]] * (1 + t / 300))), "demo-build"))
        n += 1
    for k in range(6):  # beta shakedown rows: must never reach results
        con.execute("INSERT INTO attempts VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (f"BETA{k}", f"P{k}", "T1", "B", "MAIN", 1, "beta", t0, t0 + 5, "fixed", 1, 0, "demo-build"))
    con.commit()
    con.close()

    # 3. demo rater sheets (IR5): 3 raters, each output rated twice
    rep = path(c, "logs") / "replies.jsonl"
    if not rep.exists():
        fail("Run 05_explain.py before make_demo_data.py (the rater sheets need the replies).")
    outs = [json.loads(x) for x in rep.read_text(encoding="utf-8").splitlines()]
    outs = [o for o in outs if o["split"] == "test" and o["rung"] in ("MAIN", "L4", "L5_matched") and o["variant"] == "v1"]
    raters = ["R1", "R2", "R3"]
    rrows = []
    for o in outs:
        good = 1 if "MOCK" in o["reply"] and pyr.random() < 0.6 else 0
        for rater in pyr.sample(raters, 2):
            flip = pyr.random() < 0.12
            fc = good ^ int(flip)
            rrows.append({"output_id": f"{o['item']}|{o['rung']}", "rater": rater, "fix_correct": fc,
                          "cause_correct": fc if pyr.random() < 0.85 else 1 - fc, "unsafe_or_misleading": int(fc == 0 and pyr.random() < 0.3),
                          "clarity_1to5": max(1, min(5, round(3 + fc + pyr.gauss(0, 0.8))))})
    write_csv(path(c, "human") / "ratings_demo.csv", rrows)

    # 4. demo survey export (per-task questionnaire), with a few rows that the import rules must drop
    srows = []
    for r in schedule(c):
        base = {"L2": 3, "MAIN": 4, "EXPERT": 4}[r["condition"]]
        srow = {"student_id": r["student_id"], "task_id": r["task_id"], "condition": r["condition"],
                "consent1": 1, "consent2": 1, "consent3": 1, "consent4": 1, "consent5": 1, "share6": int(pyr.random() < 0.7),
                "submitted_at": f"2027-03-{10 + int(r['student_id'][1:]) % 15:02d} {9 + r['position']:02d}:{pyr.randint(0, 59):02d}",
                "duration_s": max(15, int(pyr.gauss(60, 20))), "attention_q": 2 if r["position"] == 3 else ""}
        for q in ("q_easy", "q_understand", "q_fix", "q_useful"):
            srow[q] = max(1, min(5, base + pyr.choice([-1, 0, 0, 1])))
        srow["length"] = pyr.choice([2, 3, 3, 3, 4])
        srows.append(srow)
    srows[0]["consent3"] = 0           # must be dropped by rule 0
    srows[2]["attention_q"] = 4        # fails the attention check (asked at position 3)
    srows.append(dict(srows[2]))       # exact duplicate
    write_csv(path(c, "human") / "survey_export_demo.csv", srows)
    say("  Wrote demo expert messages, station.sqlite, ratings_demo.csv and survey_export_demo.csv (all SYNTHETIC).")
    done("python 04_src/05_explain.py  (again, so L3 and EXPERT can use the demo expert messages)")


if __name__ == "__main__":
    main()
