"""Compile every item and keep the first error message only (baseline rule, Santos & Becker 2024, section 3.1).

C tasks use GCC. Arduino sketches use arduino-cli in real mode. In demo mode, or when a compiler is
missing, the recorded diagnostic is used and the log says so in the 'diag_source' column.

Run:    python 04_src/04_compile.py
Output: 02_data/interim/diagnostics.csv
"""
import json
import pathlib
import shutil
import subprocess

from common import cfg, path, items, write_csv, say, done, is_demo

# First errors recorded with GCC 13.3 on the starter's C tasks (used only when GCC is missing).
RECORDED_C = {
    "t1_flipped_assignment": "main.c:5:11: error: lvalue required as left operand of assignment",
    "t2_const_instead_of_define": "main.c:3:2: error: invalid preprocessing directive #const",
    "t3_keyword_as_name": "main.c:4:15: error: expected '{' before '=' token",
    "t4_missing_parameter": "main.c:4:13: error: 'fahrenheit' undeclared (first use in this function)",
    "t5_missing_curly_brace": "main.c:4:5: error: expected declaration specifiers before 'return'",
    "t6_reassigning_constant": "main.c:4:7: error: assignment of read-only parameter 'n'",
}


def first_error(text: str) -> str:
    for ln in text.splitlines():
        if "error:" in ln:
            return ln.strip()
    return ""


def gcc_first_error(c, item) -> str:
    d = pathlib.Path(item["dir"])
    r = subprocess.run([c["compiler"]["gcc"], "-fsyntax-only", item["file"]], cwd=d, capture_output=True, text=True)
    return first_error(r.stderr)


def arduino_first_error(c, item) -> str:
    d = pathlib.Path(item["dir"])
    r = subprocess.run([c["compiler"]["arduino_cli"], "compile", "--fqbn", c["compiler"]["fqbn"], "--format", "json", str(d)],
                       capture_output=True, text=True)
    try:
        out = json.loads(r.stdout)
        diags = (out.get("builder_result") or {}).get("diagnostics") or []
        for dg in diags:
            if str(dg.get("severity", "")).upper() == "ERROR":
                return f"{pathlib.Path(dg.get('file', item['file'])).name}:{dg.get('line')}:{dg.get('column')}: error: {dg.get('message')}"
        return first_error(out.get("compiler_err", "") or r.stderr)
    except json.JSONDecodeError:
        return first_error(r.stdout + "\n" + r.stderr)


def main() -> None:
    c = cfg()
    have_gcc = shutil.which(c["compiler"]["gcc"]) is not None
    have_cli = shutil.which(c["compiler"]["arduino_cli"]) is not None
    rows = []
    for split in ("c", "dev", "test"):
        for it in items(c, split):
            if it["kind"] == "c":
                if have_gcc:
                    diag, src = gcc_first_error(c, it), "gcc"
                else:
                    diag, src = RECORDED_C[it["id"]], "recorded_gcc13.3"
            else:
                if have_cli and not is_demo(c):
                    diag, src = arduino_first_error(c, it), "arduino-cli"
                else:
                    diag, src = it["demo_diagnostic"], "recorded_demo"
            rows.append({"split": split, "item": it["id"], "category": it["category"], "diag_source": src, "first_error": diag})
    out = path(c, "interim") / "diagnostics.csv"
    write_csv(out, rows)
    srcs = sorted({r["diag_source"] for r in rows})
    say(f"  {len(rows)} items. Diagnostic sources: {', '.join(srcs)}")
    if not is_demo(c) and not have_cli:
        say("  WARNING: arduino-cli not found. Real Arduino diagnostics are missing. See Appendix A, section A5.")
    done("python 04_src/05_explain.py --limit 3 --dry-run   (then without flags)")


if __name__ == "__main__":
    main()
