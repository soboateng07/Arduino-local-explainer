import os
import pathlib
import sys

os.environ.setdefault("STUDY_MODE", "demo")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "04_src"))
