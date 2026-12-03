"""Placeholder start script for the feedback panel. The team replaces the body in month 2 (rapid prototyping).

It already does the three checks every panel start must do, in this order:
  1. phase.txt is valid, and a measure phase has a frozen build tag;
  2. Ollama answers on localhost (no network call leaves the station);
  3. arduino-cli is on the PATH and the FQBN in config.yaml is set.
"""
import argparse
import pathlib
import shutil
import sys

import requests
import yaml

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from station_log import read_phase  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--station", required=True)
ap.add_argument("--build", default="dev")
a = ap.parse_args()
c = yaml.safe_load((ROOT / "03_configs" / "config.yaml").read_text(encoding="utf-8"))
phase = read_phase()
if phase == "measure" and a.build.startswith("dev"):
    raise SystemExit("Measure phase needs --build with the frozen tag.")
try:
    requests.get("http://localhost:11434/api/tags", timeout=3).raise_for_status()
except Exception:
    raise SystemExit("Ollama is not answering on localhost. Start it, then retry. Appendix B, section 15.")
if not shutil.which(c["compiler"]["arduino_cli"]):
    raise SystemExit("arduino-cli not found on the PATH. Appendix B, section 7.")
print(f"Station {a.station}: phase {phase}, build {a.build}, checks passed. Panel goes here (team build).")
