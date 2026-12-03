"""Delete every demo output before the real run. It asks before deleting.

Run:  python 04_src/clean_demo.py
"""
import shutil

from common import ROOT

TARGETS = ["05_experiments/cache", "05_experiments/logs", "06_results/tables", "06_results/figures", "02_data/interim",
           "02_data/human/station.sqlite", "02_data/human/ratings_demo.csv", "02_data/human/survey_export_demo.csv",
           "02_data/human/schedule.csv", "02_data/expert/expert_messages.csv", "release/SHA256SUMS"]

print("This deletes all demo outputs:\n  " + "\n  ".join(TARGETS))
if input("Type DELETE to continue: ").strip() != "DELETE":
    raise SystemExit("Nothing deleted.")
for t in TARGETS:
    p = ROOT / t
    if p.is_dir():
        for child in p.iterdir():
            if child.name != ".gitkeep":
                shutil.rmtree(child) if child.is_dir() else child.unlink()
    elif p.exists():
        p.unlink()
print("Demo outputs deleted. Set 'mode: real' in 03_configs/config.yaml and fill every CHECK line before the first real run.")
