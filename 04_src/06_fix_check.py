"""Apply the fix in every reply and log the raw check components. The scorer turns them into metrics.

A reply can carry a fix in two ways: a JSON patch (fix_line, fix_text) or a full code block.
Components logged per reply:
  has_fix     the reply contains a usable fix
  fix_exact   the patched code equals the reference fix (whitespace ignored)
  compile_ok  the patched code compiles (GCC for C tasks, arduino-cli for sketches), or blank if no compiler
  run_ok      C tasks only: the program runs and prints the expected output
  board_ok    sketches only, real mode with a board: the serial line matches (blank otherwise)
Run:    python 04_src/06_fix_check.py
Output: 05_experiments/logs/fix_checks.csv
"""
import json
import pathlib
import re
import shutil
import subprocess
import tempfile

from common import cfg, path, items, write_csv, say, done, is_demo


def norm(code: str) -> str:
    return re.sub(r"\s+", "", code)


def extract_fix(reply: str, buggy: str):
    """Return the patched code, or None when the reply carries no usable fix."""
    try:
        js = json.loads(reply)
        if isinstance(js, dict) and js.get("fix_line"):
            lines = buggy.splitlines()
            n = int(js["fix_line"])
            if not 1 <= n <= len(lines):
                return None
            text = js.get("fix_text")
            if text is None:
                return None
            if text == "":
                del lines[n - 1]
            else:
                lines[n - 1] = text
            return "\n".join(lines) + "\n"
        if isinstance(js, dict):
            return None
    except (json.JSONDecodeError, ValueError, TypeError):
        pass
    blocks = re.findall(r"```[a-zA-Z+]*\n(.*?)```", reply, flags=re.S)
    blocks = [b for b in blocks if len(b.splitlines()) >= max(3, len(buggy.splitlines()) // 2)]
    return blocks[-1] if blocks else None


def check_c(code: str, expected: str, gcc: str):
    with tempfile.TemporaryDirectory() as td:
        src = pathlib.Path(td) / "main.c"
        src.write_text(code, encoding="utf-8")
        r = subprocess.run([gcc, str(src), "-o", str(pathlib.Path(td) / "a.out")], capture_output=True, text=True)
        if r.returncode != 0:
            return False, False
        try:
            out = subprocess.run([str(pathlib.Path(td) / "a.out")], capture_output=True, text=True, timeout=5).stdout
        except subprocess.TimeoutExpired:
            return True, False
        return True, out == expected


def check_arduino(c, code: str, sid: str):
    with tempfile.TemporaryDirectory() as td:
        d = pathlib.Path(td) / sid
        d.mkdir()
        (d / f"{sid}.ino").write_text(code, encoding="utf-8")
        r = subprocess.run([c["compiler"]["arduino_cli"], "compile", "--fqbn", c["compiler"]["fqbn"], str(d)], capture_output=True, text=True)
        return r.returncode == 0


def main() -> None:
    c = cfg()
    gcc = shutil.which(c["compiler"]["gcc"])
    cli = shutil.which(c["compiler"]["arduino_cli"]) if not is_demo(c) else None
    lookup = {}
    for split in ("c", "dev", "test"):
        for it in items(c, split):
            lookup[it["id"]] = it
    rows = []
    replies = path(c, "logs") / "replies.jsonl"
    if not replies.exists():
        raise SystemExit("Run 04_src/05_explain.py first.")
    compile_cache = {}
    for line in replies.read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        it = lookup[rec["item"]]
        cand = extract_fix(rec["reply"], it["code"])
        row = {k: rec[k] for k in ("split", "item", "category", "rung", "variant")}
        row.update(has_fix=int(cand is not None), fix_exact="", compile_ok="", run_ok="", board_ok="", check_mode="")
        if cand is not None:
            row["fix_exact"] = int(norm(cand) == norm(it["fix_code"]))
            key = (it["id"], norm(cand))
            if it["kind"] == "c" and gcc:
                if key not in compile_cache:
                    compile_cache[key] = check_c(cand, it["expected_output"], gcc)
                ok_c, ok_r = compile_cache[key]
                row.update(compile_ok=int(ok_c), run_ok=int(ok_r), check_mode="gcc_run")
            elif it["kind"] == "arduino" and cli:
                if key not in compile_cache:
                    compile_cache[key] = check_arduino(c, cand, it["id"])
                row.update(compile_ok=int(compile_cache[key]), check_mode="arduino_compile")
            else:
                row.update(check_mode="reference_match")
        rows.append(row)
    write_csv(path(c, "logs") / "fix_checks.csv", rows)
    modes = sorted({r["check_mode"] for r in rows if r["check_mode"]})
    say(f"  {len(rows)} replies checked. Check modes: {', '.join(modes)}")
    done("python 04_src/07_ladder.py")


if __name__ == "__main__":
    main()
