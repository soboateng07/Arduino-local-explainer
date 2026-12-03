"""Human arm: the primary test and the supporting models (proposal 6.5b).

Primary: Weibull accelerated failure time model on time to a working fix. Skips and time-outs are
right-censored. Fixed effects: condition, task, position. Intervals and p-values come from a cluster
bootstrap over students (the replicate unit). exp(coefficient) is the time ratio: below 1 means faster.
Family: MAIN vs L2, EXPERT vs L2, MAIN vs EXPERT, with Holm. Outcome class from the 90% interval
against the margin fixed in config.yaml (gain, equivalent, inconclusive, worse).
Supporting: mixed model on log time (fixed attempts), GEE models for fix rate and help calls.

Run:    python 04_src/11_trial_analysis.py
Output: 06_results/tables/table3_trial.csv, table3_supporting.csv, 05_experiments/logs/trial_summary.json
"""
import json
import warnings

import numpy as np
import pandas as pd

import stats
from common import cfg, path, write_csv, say, done, is_demo

warnings.filterwarnings("ignore")
CONTRASTS = {"MAIN_vs_L2": ("MAIN", None), "EXPERT_vs_L2": ("EXPERT", None), "MAIN_vs_EXPERT": ("MAIN", "EXPERT")}


def design(df: pd.DataFrame) -> pd.DataFrame:
    X = pd.DataFrame({"duration": df["time_s"].clip(lower=1.0), "event": df["fixed"]})
    X["cond_MAIN"] = (df["condition"] == "MAIN").astype(float)
    X["cond_EXPERT"] = (df["condition"] == "EXPERT").astype(float)
    for t in sorted(df["task_id"].unique())[1:]:
        X[f"task_{t}"] = (df["task_id"] == t).astype(float)
    X["position"] = df["position"].astype(float)
    return X


def fit_coefs(df: pd.DataFrame) -> dict:
    from lifelines import WeibullAFTFitter
    m = WeibullAFTFitter(penalizer=1e-4)
    m.fit(design(df).reset_index(drop=True), duration_col="duration", event_col="event")
    p = m.params_["lambda_"]
    return {"MAIN": float(p["cond_MAIN"]), "EXPERT": float(p["cond_EXPERT"])}


def contrast(coefs: dict, a: str, b: str | None) -> float:
    return coefs[a] - (coefs[b] if b else 0.0)


def cluster_boot(df: pd.DataFrame, reps: int, seed: int) -> list[dict]:
    rng = np.random.default_rng(seed)
    studs = df["student_id"].unique()
    groups = {s: g for s, g in df.groupby("student_id")}
    out = []
    for _ in range(reps):
        pick = rng.choice(studs, size=len(studs), replace=True)
        bdf = pd.concat([groups[s] for s in pick], ignore_index=True)
        try:
            out.append(fit_coefs(bdf))
        except Exception:  # noqa: BLE001  (a rare non-converging resample is skipped and counted)
            continue
    return out


def summarise(point: dict, boots: list[dict], margin: float) -> list[dict]:
    rows, pvals = [], []
    for name, (a, b) in CONTRASTS.items():
        est = contrast(point, a, b)
        bs = np.array([contrast(x, a, b) for x in boots])
        lo90, hi90 = np.exp(np.quantile(bs, [0.05, 0.95]))
        lo95, hi95 = np.exp(np.quantile(bs, [0.025, 0.975]))
        p = stats.boot_p_two_sided(bs, 0.0)
        pvals.append(p)
        rows.append({"contrast": name, "time_ratio": round(float(np.exp(est)), 3), "ci90_lo": round(lo90, 3), "ci90_hi": round(hi90, 3),
                     "ci95_lo": round(lo95, 3), "ci95_hi": round(hi95, 3), "p_boot": round(p, 4),
                     "class": stats.classify_ratio(lo90, hi90, margin), "equivalent_tost": stats.tost_from_ci(lo90, hi90, margin, 1 / margin)})
    for r, padj in zip(rows, stats.holm(pvals)):
        r["p_holm"] = round(padj, 4)
    return rows


def supporting(df: pd.DataFrame) -> list[dict]:
    import statsmodels.api as sm
    import statsmodels.formula.api as smf
    out = []
    fx = df[df["fixed"] == 1].copy()
    fx["log_t"] = np.log(fx["time_s"].clip(lower=1.0))
    lmm = smf.mixedlm("log_t ~ C(condition, Treatment('L2')) + C(task_id) + position", fx, groups=fx["student_id"]).fit(reml=True)
    for k in ("MAIN", "EXPERT"):
        term = f"C(condition, Treatment('L2'))[T.{k}]"
        out.append({"model": "LMM log time, fixed attempts (supporting)", "term": f"{k} vs L2", "ratio_or_or": round(float(np.exp(lmm.params[term])), 3),
                    "ci95_lo": round(float(np.exp(lmm.conf_int().loc[term, 0])), 3), "ci95_hi": round(float(np.exp(lmm.conf_int().loc[term, 1])), 3)})
    for name, fam, y in (("GEE fix rate (odds ratio)", sm.families.Binomial(), "fixed"), ("GEE help calls (rate ratio)", sm.families.Poisson(), "help_calls")):
        g, note = None, ""
        for rhs in ("C(condition, Treatment('L2')) + C(task_id) + position", "C(condition, Treatment('L2'))"):
            try:
                cand = smf.gee(f"{y} ~ {rhs}", "student_id", df, family=fam, cov_struct=sm.cov_struct.Exchangeable()).fit()
                if np.all(np.isfinite(cand.params)) and np.all(np.isfinite(cand.bse)):
                    g, note = cand, ("" if "task_id" in rhs else "condition-only model: too few events for task terms")
                    break
            except Exception:  # noqa: BLE001
                continue
        for k in ("MAIN", "EXPERT"):
            term = f"C(condition, Treatment('L2'))[T.{k}]"
            if g is None:
                out.append({"model": name + " (supporting)", "term": f"{k} vs L2", "ratio_or_or": "", "ci95_lo": "", "ci95_hi": "",
                            "note": "not estimable: too few non-fixed attempts"})
                continue
            ci = g.conf_int().loc[term]
            if abs(g.params[term]) > 8 or not np.isfinite(ci).all():
                out.append({"model": name + " (supporting)", "term": f"{k} vs L2", "ratio_or_or": "", "ci95_lo": "", "ci95_hi": "",
                            "note": "not estimable: separation (almost no non-fixed attempts in one condition)"})
                continue
            out.append({"model": name + " (supporting)", "term": f"{k} vs L2", "ratio_or_or": round(float(np.exp(g.params[term])), 3),
                        "ci95_lo": round(float(np.exp(ci[0])), 3), "ci95_hi": round(float(np.exp(ci[1])), 3), "note": note})
    return out


def main() -> None:
    c = cfg()
    df = pd.read_csv(path(c, "interim") / "attempts.csv")
    reps = c["demo"]["bootstrap_reps"] if is_demo(c) else c["null_plan"]["bootstrap_reps"]
    margin = c["null_plan"]["time_ratio_margin"]
    seed = c["seeds"]["bootstrap"]
    say(f"  {df['student_id'].nunique()} students, {len(df)} attempts, {int((df['fixed'] == 0).sum())} censored. Bootstrap reps: {reps}.")
    point = fit_coefs(df)
    boots = cluster_boot(df, reps, seed)
    rows = summarise(point, boots, margin)
    for r in rows:
        r["subset"] = "all"
    summary = {"n_students": int(df["student_id"].nunique()), "n_attempts": int(len(df)), "boot_ok": len(boots), "boot_requested": reps, "by_category": {}}
    for cat in ("B", "I"):
        sub = df[df["category"] == cat]
        cp = fit_coefs(sub)
        cb = cluster_boot(sub, reps, seed + 1)
        crow = summarise(cp, cb, margin)[0]  # MAIN vs L2 only
        crow["subset"] = f"category {cat} (supporting)"
        rows.append(crow)
        summary["by_category"][cat] = crow
    write_csv(path(c, "tables") / "table3_trial.csv", rows)
    write_csv(path(c, "tables") / "table3_supporting.csv", supporting(df))
    summary["primary"] = rows[0]
    (path(c, "logs") / "trial_summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    say(f"  Primary MAIN vs L2: ratio {rows[0]['time_ratio']} (90% CI {rows[0]['ci90_lo']} to {rows[0]['ci90_hi']}), class: {rows[0]['class']}")
    done("python 04_src/12_positive_control.py")


if __name__ == "__main__":
    main()
