import json
import pathlib
import shutil
import subprocess
import importlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
gcc = shutil.which("gcc")


@pytest.fixture(scope="module", autouse=True)
def tasks():
    importlib.import_module("02_make_c_tasks").main()


@pytest.mark.skipif(gcc is None, reason="GCC not installed")
def test_task2_matches_baseline_figure_1a():
    d = ROOT / "02_data" / "c_tasks" / "t2_const_instead_of_define"
    r = subprocess.run([gcc, "-fsyntax-only", "main.c"], cwd=d, capture_output=True, text=True)
    first = next(ln for ln in r.stderr.splitlines() if "error:" in ln)
    assert first == "main.c:3:2: error: invalid preprocessing directive #const"


@pytest.mark.skipif(gcc is None, reason="GCC not installed")
def test_every_task_breaks_and_every_fix_works(tmp_path):
    for d in sorted(p for p in (ROOT / "02_data" / "c_tasks").iterdir() if p.is_dir()):
        meta = json.loads((d / "meta.json").read_text())
        assert subprocess.run([gcc, "-fsyntax-only", "main.c"], cwd=d, capture_output=True).returncode != 0
        exe = tmp_path / d.name
        assert subprocess.run([gcc, str(d / "fix.c"), "-o", str(exe)], capture_output=True).returncode == 0
        assert subprocess.run([str(exe)], capture_output=True, text=True).stdout == meta["expected_output"]
