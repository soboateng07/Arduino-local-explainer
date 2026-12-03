"""End-to-end checks on the demo: identical items for every rung, one scorer, beta rows excluded, wiring."""
import csv
import importlib
import pathlib
import subprocess
import sys

import pytest

import scorer
from common import cfg, path

ROOT = pathlib.Path(__file__).resolve().parents[1]


def run(script):
    r = subprocess.run([sys.executable, str(ROOT / "04_src" / script)], cwd=ROOT, capture_output=True, text=True,
                       env={**__import__("os").environ, "STUDY_MODE": "demo"})
    assert r.returncode == 0, r.stderr[-2000:]


@pytest.fixture(scope="module", autouse=True)
def pipeline():
    for s in ("02_make_c_tasks.py", "03_build_audit_set.py", "04_compile.py", "05_explain.py", "latin_square.py",
              "make_demo_data.py", "05_explain.py", "06_fix_check.py", "10_import_station.py"):
        run(s)


def rows():
    with open(path(cfg(), "logs") / "fix_checks.csv", newline="") as fh:
        return list(csv.DictReader(fh))


def test_identical_items_for_every_rung():
    r = rows()
    main_items = set(scorer.per_item(r, "MAIN", "test"))
    for rung in {x["rung"] for x in r if x["split"] == "test"}:
        if rung == "EXPERT" or rung.startswith("L3"):
            continue
        assert set(scorer.per_item(r, rung, "test")) == main_items, rung


def test_scorer_is_the_only_metric():
    r = rows()
    by_hand = sum(1 for x in r if x["rung"] == "L4" and x["split"] == "c" and x["run_ok"] == "1") / 6
    assert scorer.rate(scorer.per_item(r, "L4", "c")) == pytest.approx(by_hand)


def test_board_block_changes_some_outputs_on_category_b():
    r = rows()
    m, l5 = scorer.per_item(r, "MAIN", "dev"), scorer.per_item(r, "L5_matched", "dev")
    cats = {x["item"]: x["category"] for x in r}
    assert any(m[i] != l5[i] for i in m if cats[i] == "B")


def test_beta_rows_never_reach_results():
    with open(path(cfg(), "interim") / "attempts.csv", newline="") as fh:
        att = list(csv.DictReader(fh))
    assert len(att) == 360
    assert not any(a["attempt_id"].startswith("BETA") for a in att)


def test_survey_rule0_drops_unticked_consent_and_refuses_missing_columns():
    imp = importlib.import_module("09_import_survey")
    cb = imp.load_codebook()
    base = {"consent1": "1", "consent2": "1", "consent3": "1", "consent4": "1", "consent5": "1", "share6": "0",
            "attention_q": "2", "duration_s": "60", "q_easy": "3", "q_understand": "4", "q_fix": "4", "q_useful": "4"}
    kept, excl = imp.clean([base, dict(base, consent2="0"), dict(base, share6="1", q_easy="4"), dict(base, attention_q="", q_fix="3")], cb)
    assert len(kept) == 3 and excl[0]["reason"].startswith("rule 0")
    assert {k["share6"] for k in kept} == {0, 1}
    with pytest.raises(SystemExit):
        imp.clean([{k: v for k, v in base.items() if k != "consent5"}], cb)
