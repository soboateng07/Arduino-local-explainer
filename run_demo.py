"""Run the whole pipeline on synthetic data with the offline mock model. No keys, no internet, no cost.
Works on Windows, macOS and Linux:   python run_demo.py
Every table and figure it makes carries the watermark SYNTHETIC DEMO DATA - not a result.
"""
import os
import subprocess
import sys
import time

STEPS = ["00_check_env.py", "02_make_c_tasks.py", "03_build_audit_set.py", "04_compile.py", "05_explain.py",
         "latin_square.py", "make_demo_data.py", "05_explain.py", "06_fix_check.py", "07_ladder.py",
         "08_ratings_agreement.py", "09_import_survey.py", "10_import_station.py", "11_trial_analysis.py",
         "12_positive_control.py", "13_cost.py", "14_tables_from_logs.py", "15_figures.py", "16_integrity_report.py"]

env = dict(os.environ, STUDY_MODE="demo", PYTHONIOENCODING="utf-8")
here = os.path.dirname(os.path.abspath(__file__))
t0 = time.time()
for i, s in enumerate(STEPS, 1):
    print(f"\n=== Step {i}/{len(STEPS)}: {s} ===", flush=True)
    r = subprocess.run([sys.executable, os.path.join(here, "04_src", s)], cwd=here, env=env)
    if r.returncode != 0:
        sys.exit(f"Step {s} failed. Read the message above, then see Appendix A, section A16 (troubleshooting).")
print(f"\nDemo finished in {time.time() - t0:.0f} s. Open 06_results/tables and 06_results/figures.")
print("Remember: these are SYNTHETIC DEMO DATA, not results. Delete them before the real run (Appendix A, A13).")
