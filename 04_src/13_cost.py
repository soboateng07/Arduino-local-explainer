"""Station cost per reply and the per-category enable decision (Table 4).

Latency and tokens come from the reply logs. Memory and temperature come from the device health log
(08_device). Energy is reported only when a USB power meter or laptop telemetry was logged (otherwise
NOT MEASURED). Hardware cost uses the prices in config.yaml (CHECK the date).

Decision rule (fixed in the proposal, 6.5 and 6.5b), per error category:
  ENABLE MODEL  if the trial class for MAIN vs L2 is 'gain' and the offline MAIN minus L2b interval is above 0
  ENABLE TABLE  if the offline MAIN minus L2b interval includes or is below 0 and the trial class is not 'worse'
  KEEP OFF      otherwise
Run:    python 04_src/13_cost.py
Output: 06_results/tables/table4_cost_decision.csv
"""
import json
import sqlite3

import scorer
import stats
from common import cfg, path, read_csv, write_csv, say, done, is_demo


def decide(trial_class: str, lo: float) -> str:
    if trial_class == "gain" and lo > 0:
        return "ENABLE MODEL"
    if lo <= 0 and trial_class != "worse":
        return "ENABLE TABLE"
    return "KEEP OFF"


def main() -> None:
    c = cfg()
    rep = read_csv(path(c, "logs") / "replies.csv")
    lat = [float(r["latency_ms"]) for r in rep if r["rung"] == "MAIN" and r["split"] == "test"]  # the cache keeps each reply's original latency
    tok = [float(r["tokens_out"] or 0) for r in rep if r["rung"] == "MAIN" and r["split"] == "test"]
    ram = "NOT MEASURED"
    db = path(c, "station_db")
    if db.exists():
        con = sqlite3.connect(db)
        v = con.execute("SELECT MAX(ram_used_mb) FROM health WHERE phase='measure'").fetchone()[0]
        con.close()
        ram = v if v is not None else "NOT MEASURED"
    trial = json.loads((path(c, "logs") / "trial_summary.json").read_text())
    fx = read_csv(path(c, "logs") / "fix_checks.csv")
    main_s, l2b = scorer.per_item(fx, "MAIN", "test"), scorer.per_item(fx, "L2b", "test")
    cats = {r["item"]: r["category"] for r in fx if r["split"] == "test"}
    reps = c["demo"]["bootstrap_reps"] if is_demo(c) else c["null_plan"]["bootstrap_reps"]
    hw = c["cost"]["kit_price_ghs"] * c["cost"]["n_kits"] + c["cost"]["laptop_price_ghs"]
    n_err = c["study"]["n_students"] * c["study"]["n_tasks"]
    rows = []
    for cat in ("B", "I"):
        ids = [i for i in main_s if cats[i] == cat]
        mean, lo, hi, _ = stats.paired_bootstrap_diff([main_s[i] for i in ids], [l2b[i] for i in ids], [cat] * len(ids), reps, c["seeds"]["bootstrap"])
        t = trial["by_category"][cat]
        rows.append({"category": cat, "time_ratio_MAIN_vs_L2": t["time_ratio"], "ci90": f"{t['ci90_lo']} to {t['ci90_hi']}", "trial_class": t["class"],
                     "offline_MAIN_minus_L2b": round(mean, 3), "offline_ci95": f"{lo:.3f} to {hi:.3f}",
                     "median_latency_ms": round(sorted(lat)[len(lat) // 2], 1) if lat else "", "mean_tokens_out": round(sum(tok) / len(tok), 1) if tok else "",
                     "peak_ram_mb": ram, "energy_j": "NOT MEASURED", "hardware_ghs_per_trial_attempt": round(hw / n_err, 2),
                     "decision": decide(t["class"], lo)})
    write_csv(path(c, "tables") / "table4_cost_decision.csv", rows)
    say("  " + "; ".join(f"{r['category']}: {r['decision']}" for r in rows).replace(";", " |"))
    done("python 04_src/14_tables_from_logs.py")


if __name__ == "__main__":
    main()
