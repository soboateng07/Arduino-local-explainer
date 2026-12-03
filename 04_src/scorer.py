"""The one scorer. Every metric in every table comes from the logged components through this module.
No other script computes its own metric (a test checks this).

fix_auto rule (fixed in the proposal):
  C tasks:        the program compiles, runs and prints the expected output (run_ok)
  Sketches, real: board_ok when a board run exists, otherwise compile_ok AND fix_exact
                  (replies that compile but differ from the reference go to instructor review)
  No compiler:    fix_exact (reference match), flagged as check_mode reference_match
"""
from __future__ import annotations


def _b(v) -> int | None:
    if v in ("", None):
        return None
    return int(float(v))


def fix_auto(row: dict) -> int:
    if not _b(row.get("has_fix")):
        return 0
    run_ok, board_ok, comp, exact = _b(row.get("run_ok")), _b(row.get("board_ok")), _b(row.get("compile_ok")), _b(row.get("fix_exact"))
    if run_ok is not None:
        return run_ok
    if board_ok is not None:
        return board_ok
    if comp is not None:
        return int(bool(comp) and bool(exact))
    return int(bool(exact))


def needs_review(row: dict) -> int:
    return int(_b(row.get("compile_ok")) == 1 and _b(row.get("fix_exact")) == 0)


def per_item(rows: list[dict], rung: str, split: str, variant: str | None = None) -> dict[str, int]:
    """item -> fix_auto for one rung. With several prompt variants, an item counts for one variant only
    when 'variant' is given; otherwise the default variant 'v1' is used."""
    v = variant or "v1"
    return {r["item"]: fix_auto(r) for r in rows if r["rung"] == rung and r["split"] == split and r["variant"] == v}


def rate(scores: dict[str, int], keep=None) -> float:
    vals = [s for k, s in scores.items() if keep is None or k in keep]
    return sum(vals) / len(vals) if vals else float("nan")
