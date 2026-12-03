"""Offline arm: Table 1 (rebuild on the six C tasks) and Table 2 (benchmark ladder on the test split).

Every rung is scored by the one scorer on identical items. Each rung is compared with the main model by a
paired bootstrap over sketches (stratified by category) and an exact McNemar test, with Holm across rungs.
It also runs the offline positive control (MAIN against MAIN_DEGRADED) and reports the prompt-variant
spread on the development split (the noise floor for the offline margin).

Run:    python 04_src/07_ladder.py
Output: 06_results/tables/table1_rebuild.csv, table2_ladder.csv, 05_experiments/logs/offline_summary.json
"""
import json

import scorer
import stats
from common import cfg, path, read_csv, write_csv, say, done, is_demo

RUNG_ORDER = ["L1", "L2", "L2b", "L3a", "L3b", "L4", "L5_error_only", "L5_board_no_code", "L5_matched", "L6", "REGIME_7B", "EXPERT"]


def main() -> None:
    c = cfg()
    rows = read_csv(path(c, "logs") / "fix_checks.csv")
    reps = c["demo"]["bootstrap_reps"] if is_demo(c) else c["null_plan"]["bootstrap_reps"]
    seed = c["seeds"]["bootstrap"]
    margin = c["null_plan"]["offline_fix_margin"]
    tables = path(c, "tables")

    # Table 1: rebuild on the C tasks
    t1 = []
    l4 = scorer.per_item(rows, "L4", "c")
    eo = scorer.per_item(rows, "L5_error_only", "c")
    l6 = scorer.per_item(rows, "L6", "c")
    for item in sorted(l4):
        t1.append({"task": item, "L4_fix": l4[item], "L5_error_only_fix": eo.get(item, ""), "L6_fix": l6.get(item, ""),
                   "baseline_gpt4_fix (REPORTED, section 3.1)": 1})
    t1.append({"task": "TOTAL", "L4_fix": sum(l4.values()), "L5_error_only_fix": sum(eo.values()) if eo else "",
               "L6_fix": sum(l6.values()) if l6 else "", "baseline_gpt4_fix (REPORTED, section 3.1)": 6})
    write_csv(tables / "table1_rebuild.csv", t1)

    # Table 2: ladder on the test split
    main_s = scorer.per_item(rows, "MAIN", "test")
    if not main_s:
        raise SystemExit("No MAIN replies on the test split. Run 05_explain.py and 06_fix_check.py.")
    items_ = sorted(main_s)
    cats = {r["item"]: r["category"] for r in rows if r["split"] == "test"}
    out, pvals = [], []
    for rung in RUNG_ORDER:
        s = scorer.per_item(rows, rung, "test")
        if not s:
            continue
        if set(s) != set(items_):
            raise SystemExit(f"Rung {rung} was not run on the identical test items. Rerun 05_explain.py.")
        a = [main_s[i] for i in items_]
        b = [s[i] for i in items_]
        mean, lo, hi, _ = stats.paired_bootstrap_diff(a, b, [cats[i] for i in items_], reps, seed)
        p = stats.mcnemar_exact(a, b)
        pvals.append(p)
        out.append({"rung": rung, "fix_rate_B": round(scorer.rate(s, {i for i in items_ if cats[i] == "B"}), 3),
                    "fix_rate_I": round(scorer.rate(s, {i for i in items_ if cats[i] == "I"}), 3), "fix_rate_all": round(scorer.rate(s), 3),
                    "main_minus_rung": round(mean, 3), "ci95_lo": round(lo, 3), "ci95_hi": round(hi, 3), "p_mcnemar": round(p, 4)})
    for row, padj in zip(out, stats.holm(pvals)):
        row["p_holm"] = round(padj, 4)
    out.insert(0, {"rung": "MAIN", "fix_rate_B": round(scorer.rate(main_s, {i for i in items_ if cats[i] == "B"}), 3),
                   "fix_rate_I": round(scorer.rate(main_s, {i for i in items_ if cats[i] == "I"}), 3), "fix_rate_all": round(scorer.rate(main_s), 3),
                   "main_minus_rung": "", "ci95_lo": "", "ci95_hi": "", "p_mcnemar": "", "p_holm": ""})
    write_csv(tables / "table2_ladder.csv", out)

    # Board block: equivalence on category I (negative control) and gain on category B, against the matched comparator
    summ = {"n_test_items": len(items_)}
    m5 = scorer.per_item(rows, "L5_matched", "test")
    for cat in ("B", "I"):
        ids = [i for i in items_ if cats[i] == cat]
        if m5 and ids:
            _, lo90, hi90, _ = stats.paired_bootstrap_diff([main_s[i] for i in ids], [m5[i] for i in ids], [cat] * len(ids), reps, seed, ci=0.90)
            summ[f"board_block_{cat}"] = {"diff_ci90": [round(lo90, 3), round(hi90, 3)],
                                          "equivalent_within_margin": stats.tost_from_ci(lo90, hi90, -margin, margin),
                                          "gain_beyond_zero": lo90 > 0}
    # Offline positive control
    deg = scorer.per_item(rows, "MAIN_DEGRADED", "test")
    if deg:
        diff = scorer.rate(main_s) - scorer.rate(deg)
        summ["positive_control"] = {"main_minus_degraded": round(diff, 3), "margin": margin, "detected": diff > margin}
    # Prompt-variant spread on the development split (noise floor)
    rates = {v: scorer.rate(scorer.per_item(rows, "MAIN", "dev", v)) for v in c["prompts"]["variants"]}
    if all(r == r for r in rates.values()):
        spread = max(rates.values()) - min(rates.values())
        summ["dev_variant_rates"] = {k: round(v, 3) for k, v in rates.items()}
        summ["dev_variant_spread"] = round(spread, 3)
        summ["spread_exceeds_margin"] = spread > margin
    summ["needs_review"] = sum(scorer.needs_review(r) for r in rows)
    (path(c, "logs") / "offline_summary.json").write_text(json.dumps(summ, indent=2), encoding="utf-8")
    say(f"  Table 1 and Table 2 written. Positive control detected: {summ.get('positive_control', {}).get('detected')}")
    if summ.get("spread_exceeds_margin"):
        say("  NOTE: the prompt-variant spread is larger than the offline margin. Raise the margin with your supervisor BEFORE the test run, and log it.")
    done("python 04_src/08_ratings_agreement.py")


if __name__ == "__main__":
    main()
