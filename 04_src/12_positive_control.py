"""Positive control for the human arm: can the pipeline see an effect of the margin's size at n = 60?

It plants a time ratio of 0.85 (the margin) for MAIN against L2 in simulated data shaped like the study
(the real schedule, censoring at 600 s, skips after 300 s, student and task spread), fits the primary
model and counts how often the 95% interval excludes 1. The share is the achieved power. A low power
lowers the claim in the paper. It never justifies adding students after the results.
In real mode the spreads come from the pilot (02_data/interim/attempts_pilot.csv, CHECK), otherwise the
defaults below are used and labelled ASSUMPTION.

Run:    python 04_src/12_positive_control.py
Output: 05_experiments/logs/positive_control.json
"""
import json
import math
import warnings

import numpy as np
import pandas as pd

from common import cfg, path, say, done, is_demo
from latin_square import schedule

warnings.filterwarnings("ignore")


def simulate(c, ratio, rng, sd_student=0.35, sd_task=0.25, sd_eps=0.6, median_s=110.0):
    rows = []
    stu = {}
    task = {f"T{i}": rng.normal(0, sd_task) for i in range(1, 7)}
    for r in schedule(c):
        stu.setdefault(r["student_id"], rng.normal(0, sd_student))
        eff = {"L2": 1.0, "MAIN": ratio, "EXPERT": 0.8}[r["condition"]]
        t = math.exp(math.log(median_s) + stu[r["student_id"]] + task[r["task_id"]] + math.log(eff) + rng.normal(0, sd_eps))
        fixed = 1
        if t > c["study"]["cap_s"]:
            t, fixed = c["study"]["cap_s"], 0
        elif t > c["study"]["skip_after_s"] and rng.random() < 0.4:
            t, fixed = rng.uniform(c["study"]["skip_after_s"], t), 0
        rows.append({**r, "time_s": t, "fixed": fixed})
    return pd.DataFrame(rows)


def main() -> None:
    from lifelines import WeibullAFTFitter
    import importlib
    trial = importlib.import_module("11_trial_analysis")
    c = cfg()
    reps = c["demo"]["positive_control_reps"] if is_demo(c) else c["null_plan"]["positive_control_reps"]
    ratio = c["null_plan"]["positive_control_ratio"]
    rng = np.random.default_rng(c["seeds"]["bootstrap"] + 99)
    hits, ests = 0, []
    for _ in range(reps):
        df = simulate(c, ratio, rng)
        m = WeibullAFTFitter(penalizer=1e-4).fit(trial.design(df), duration_col="duration", event_col="event")
        coef = m.params_["lambda_"]["cond_MAIN"]
        ci = m.confidence_intervals_.loc[("lambda_", "cond_MAIN")]
        ests.append(math.exp(coef))
        hits += int(math.exp(ci.iloc[1]) < 1.0)
    power = hits / reps
    res = {"planted_ratio": ratio, "reps": reps, "detected_share (achieved power)": round(power, 3),
           "mean_estimate": round(float(np.mean(ests)), 3), "spreads": "ASSUMPTION defaults (replace with pilot values)",
           "pass": power >= 0.8}
    (path(c, "logs") / "positive_control.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    say(f"  Planted ratio {ratio}: detected in {hits}/{reps} runs (power {power:.2f}); mean estimate {res['mean_estimate']}.")
    if power < 0.8:
        say("  NOTE: power is below 0.8. Report it, and keep the claim to what the interval shows.")
    done("python 04_src/13_cost.py")


if __name__ == "__main__":
    main()
