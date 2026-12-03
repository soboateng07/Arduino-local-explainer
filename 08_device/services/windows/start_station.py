"""Starts the health logger and the panel on a Windows station laptop.

Task Scheduler: trigger "At log on", action "Start a program":
    Program:   C:\\Users\\<you>\\arduino-local-explainer\\.venv\\Scripts\\pythonw.exe
    Arguments: 08_device\\services\\windows\\start_station.py --station ST1
    Start in:  C:\\Users\\<you>\\arduino-local-explainer
CHECK: repository path and station ID for each laptop.
"""
import argparse
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
ap = argparse.ArgumentParser()
ap.add_argument("--station", required=True)
a = ap.parse_args()
py = sys.executable
subprocess.Popen([py, "08_device/station/health_logger.py", "--db", "02_data/human/station.sqlite",
                  "--station", a.station, "--every", "30"], cwd=ROOT)
subprocess.Popen([py, "08_device/station/panel_start.py", "--station", a.station], cwd=ROOT)
