import importlib
import json
import pathlib

import pytest

import prompts
import rules
from common import cfg, items

ROOT = pathlib.Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module", autouse=True)
def built():
    importlib.import_module("03_build_audit_set").main()


def test_every_mutation_changes_code_and_ids_are_neutral():
    c = cfg()
    for split in ("dev", "test"):
        for it in items(c, split):
            assert it["code"] != it["fix_code"]
            assert it["category"] not in it["id"] and it["error_type"] not in it["id"]


def test_split_is_frozen_and_disjoint():
    s = json.loads((ROOT / "02_data" / "audit" / "split.json").read_text())
    assert not set(s["dev"]) & set(s["test"])
    importlib.import_module("03_build_audit_set").main()
    assert json.loads((ROOT / "02_data" / "audit" / "split.json").read_text()) == s


def test_l4_prompt_is_the_authors_template_word_for_word():
    p = prompts.l4("int x", "e")
    assert p == "Code:\n```\nint x\n```\nOutput:\n```\ne\n```\nPlain English explanation of why running the above code causes an error and how to fix the problem"


def test_wiring_main_and_matched_differ_only_by_board_block():
    board = {"fqbn": "arduino:avr:uno", "pin_sheet": {"LED_PIN": 13}}
    with_b = prompts.main_prompt("code", "err", board, "v1")
    without = prompts.main_prompt("code", "err", None, "v1")
    assert with_b != without
    assert with_b.replace(prompts.board_text(board) + "\n", "") == without


def test_lookup_rule_fixes_a_missing_semicolon():
    code = "void setup() {\n  delay(10)\n}\n"
    text, line, fix = rules.lookup("x.ino:3:1: error: expected ';' before '}' token", code)
    assert line == 2 and fix == "  delay(10);"
