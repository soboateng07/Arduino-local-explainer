"""Figures 2 and 3, made from the result tables. Greyscale with one deep-olive highlight.
Demo figures carry the watermark. PNG for drafts, PDF for the journal.

Run:    python 04_src/15_figures.py
Output: 06_results/figures/fig2_time_ratios.png/.pdf, fig3_board_block.png/.pdf
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from common import cfg, path, read_csv, say, done, is_demo, WATERMARK  # noqa: E402

OLIVE = "#556B2F"


def mark(fig, c):
    if is_demo(c):
        fig.text(0.5, 0.5, WATERMARK, ha="center", va="center", fontsize=16, color="#999999", alpha=0.45, rotation=20)


def main() -> None:
    c = cfg()
    out = path(c, "figures")
    m = c["null_plan"]["time_ratio_margin"]
    rows = read_csv(path(c, "tables") / "table3_trial.csv")
    fig, ax = plt.subplots(figsize=(7.0, 3.4))
    ax.axvspan(m, 1 / m, color=OLIVE, alpha=0.15, label=f"equivalence band {m} to {1 / m:.2f}")
    ax.axvline(1.0, color="black", lw=0.8)
    for i, r in enumerate(rows):
        y = len(rows) - i
        ax.plot([float(r["ci95_lo"]), float(r["ci95_hi"])], [y, y], color="#7f7f7f", lw=1)
        ax.plot([float(r["ci90_lo"]), float(r["ci90_hi"])], [y, y], color="black", lw=3)
        ax.plot(float(r["time_ratio"]), y, "o", color="black")
    ax.set_yticks(range(len(rows), 0, -1))
    ax.set_yticklabels([f"{r['contrast']} ({r['subset'].replace(' (supporting)', ', supporting')})" for r in rows], fontsize=8)
    ax.set_xlabel("Time ratio to a working fix (below 1 = faster)\nthick bar: 90% CI, thin bar: 95% CI", fontsize=8)
    ax.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.32), frameon=False)
    fig.tight_layout()
    mark(fig, c)
    for ext in ("png", "pdf"):
        fig.savefig(out / f"fig2_time_ratios.{ext}", dpi=200)
    plt.close(fig)

    lad = {r["rung"]: r for r in read_csv(path(c, "tables") / "table2_ladder.csv")}
    show = [k for k in ("L2b", "L4", "L5_matched", "MAIN", "REGIME_7B", "L6", "EXPERT") if k in lad]
    fig, ax = plt.subplots(figsize=(6.5, 3.0))
    w = 0.38
    for j, k in enumerate(show):
        hl = k in ("MAIN", "L5_matched")
        ax.bar(j - w / 2, float(lad[k]["fix_rate_B"]), w, color=OLIVE if k == "MAIN" else ("#4d4d4d" if hl else "#9e9e9e"), edgecolor="black")
        ax.bar(j + w / 2, float(lad[k]["fix_rate_I"]), w, color="white", edgecolor="black", hatch="//")
    ax.set_xticks(range(len(show)))
    ax.set_xticklabels(show, fontsize=8)
    ax.set_ylabel("Correct-fix rate")
    ax.set_ylim(0, 1.05)
    ax.set_title("Board block: category B (solid) and category I (hatched, negative control)", fontsize=9)
    fig.tight_layout()
    mark(fig, c)
    for ext in ("png", "pdf"):
        fig.savefig(out / f"fig3_board_block.{ext}", dpi=200)
    plt.close(fig)
    say("  fig2_time_ratios and fig3_board_block written (PNG and PDF).")
    done("python 04_src/16_integrity_report.py")


if __name__ == "__main__":
    main()
