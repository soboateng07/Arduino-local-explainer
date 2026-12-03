"""Produce the reply of every rung for every item (offline arm). Replies are cached before any session.

Rungs: L1 generic hint, L2 stock message, L2b lookup rule, L3a/L3b retrieval, L4 rebuilt baseline,
L5 error-only, L5 board-without-code, L5 matched comparator (no board), MAIN (with board),
MAIN_DEGRADED (positive control), REGIME_7B, L6 (API, sketches only), EXPERT ceiling.

Run in three steps (Appendix A, section A9):
    python 04_src/05_explain.py --dry-run            # print one prompt, call nothing
    python 04_src/05_explain.py --limit 10           # first ten items only, then check cost
    python 04_src/05_explain.py                      # full run (resumes from the cache)
Options: --split c|dev|test (repeatable), --rungs MAIN,L4 ...
Output: 05_experiments/logs/replies.jsonl and replies.csv
"""
import argparse
import json
import random

import prompts
import rules
from common import cfg, path, items, read_csv, write_csv, sha256_text, say, done, is_demo
from llm_client import Client

MODEL_RUNGS = ["L4", "L5_error_only", "L5_board_no_code", "L5_matched", "MAIN", "MAIN_DEGRADED", "REGIME_7B", "L6"]
VARIANT_RUNGS = {"L5_board_no_code", "L5_matched", "MAIN"}
ALL_RUNGS = ["L1", "L2", "L2b", "L3a", "L3b", "EXPERT"] + MODEL_RUNGS


def degrade(code: str, board: dict | None, seed: int):
    """Positive-control copy: keep only the first 3 lines of code and shuffle the pin sheet."""
    cut = "\n".join(code.splitlines()[:3]) + "\n// (rest of sketch removed)\n"
    if board:
        b = dict(board)
        pins = list(b.get("pin_sheet", {}).items())
        vals = [v for _, v in pins]
        random.Random(seed).shuffle(vals)
        b["pin_sheet"] = {k: v for (k, _), v in zip(pins, vals)}
        b["installed_libraries"] = []
        board = b
    return cut, board


def build_prompt(rung, it, err, board, variant):
    if rung == "L4" or (rung == "L6" and it["kind"] == "c"):  # C tasks: the baseline's own prompt for every model
        return prompts.l4(it["code"], err)
    if rung == "L5_error_only":
        return prompts.l5_error_only(err)
    if rung == "L5_board_no_code":
        return prompts.main_prompt(None, err, board, variant)
    if rung == "L5_matched":
        return prompts.main_prompt(it["code"], err, None, variant)
    if rung in ("MAIN", "REGIME_7B", "L6"):
        return prompts.main_prompt(it["code"], err, board, variant)
    if rung == "MAIN_DEGRADED":
        code, b = degrade(it["code"], board, 11)
        return prompts.main_prompt(code, err, b, variant)
    raise ValueError(rung)


def tfidf_retriever(c, dev_items, diag, expert, use_line):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    docs, keys = [], []
    for it in dev_items:
        if it["id"] in expert:
            q = diag[it["id"]] + ((" " + offending_line(it["code"], diag[it["id"]])) if use_line else "")
            docs.append(q)
            keys.append(it["id"])
    if not docs:
        return None
    vec = TfidfVectorizer(token_pattern=r"[A-Za-z_][A-Za-z0-9_]+|'[^']+'").fit(docs)
    mat = vec.transform(docs)

    def query(it):
        q = diag[it["id"]] + ((" " + offending_line(it["code"], diag[it["id"]])) if use_line else "")
        sims = cosine_similarity(vec.transform([q]), mat)[0]
        best = int(sims.argmax())
        return keys[best], expert[keys[best]]["message"]
    return query


def offending_line(code: str, err: str) -> str:
    import re
    m = re.search(r":(\d+):", err)
    if not m:
        return ""
    n = int(m.group(1))
    lines = code.splitlines()
    return lines[n - 1] if 0 < n <= len(lines) else ""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", action="append")
    ap.add_argument("--rungs")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    c = cfg()
    splits = a.split or ["c", "dev", "test"]
    rungs = a.rungs.split(",") if a.rungs else ALL_RUNGS
    diag = {r["item"]: r["first_error"] for r in read_csv(path(c, "interim") / "diagnostics.csv")}
    exp_file = path(c, "expert") / "expert_messages.csv"
    expert = {r["item"]: r for r in read_csv(exp_file)} if exp_file.exists() else {}
    if not expert:
        say("  NOTE: no expert messages yet (02_data/expert/expert_messages.csv). L3 and EXPERT are skipped.")
    client, l6client = Client("model"), Client("l6")
    dev_items = items(c, "dev")
    retr = {"L3a": tfidf_retriever(c, dev_items, diag, expert, False), "L3b": tfidf_retriever(c, dev_items, diag, expert, True)}
    variants = c["prompts"]["variants"]
    log_jsonl = path(c, "logs") / "replies.jsonl"
    rows, n_calls = [], 0
    with open(log_jsonl, "w", encoding="utf-8") as fh:
        for split in splits:
            its = items(c, split)[: a.limit] if a.limit else items(c, split)
            for it in its:
                err = diag[it["id"]]
                board = json.loads((path(c, "audit") / split / it["id"] / "board.json").read_text()) if it["kind"] == "arduino" else None
                for rung in rungs:
                    if it["kind"] == "c" and rung not in ("L4", "L5_error_only", "L6", "L1", "L2"):
                        continue
                    if rung == "L6" and not (c["l6_api"]["enabled"] or is_demo(c)):
                        continue
                    if rung in ("L3a", "L3b", "EXPERT") and (not expert or split == "dev" and rung != "EXPERT"):
                        continue
                    for v in (variants if rung in VARIANT_RUNGS else ["v1"]):
                        rec = {"split": split, "item": it["id"], "category": it["category"], "rung": rung, "variant": v}
                        if rung == "L1":
                            rec.update(reply=prompts.GENERIC_HINT, latency_ms=0, tokens_out=0, model="none", cached=False)
                        elif rung == "L2":
                            rec.update(reply=err, latency_ms=0, tokens_out=0, model="stock", cached=False)
                        elif rung == "L2b":
                            text, ln, fx = rules.lookup(err, it["code"])
                            body = {"explanation": text, "fix_line": ln, "fix_text": fx} if ln else {"explanation": text}
                            rec.update(reply=json.dumps(body), latency_ms=0, tokens_out=0, model="rules", cached=False)
                        elif rung in ("L3a", "L3b"):
                            if retr[rung] is None:
                                continue
                            src, msg = retr[rung](it)
                            rec.update(reply=msg, latency_ms=0, tokens_out=0, model=f"tfidf:{src}", cached=False)
                        elif rung == "EXPERT":
                            e = expert.get(it["id"])
                            if not e:
                                continue
                            rec.update(reply=json.dumps({"explanation": e["message"], "fix_line": int(e["fix_line"]) if e.get("fix_line") else None,
                                                         "fix_text": e.get("fix_text")}), latency_ms=0, tokens_out=0, model="expert", cached=False)
                        else:
                            p = build_prompt(rung, it, err, board, v)
                            if a.dry_run:
                                say("----- PROMPT (" + rung + ", " + it["id"] + ") -----\n" + p + "\n----- END -----")
                                say("Dry run: nothing was sent. Remove --dry-run to call the model.")
                                return
                            truth = {"item": it["id"], "rung": rung, "category": it["category"], "code": it["code"], "fix_code": it["fix_code"]}
                            override = c["regime_model"] if rung == "REGIME_7B" else None
                            res = (l6client if rung == "L6" else client).ask(p, run_tag=f"{rung}:{v}", truth=truth, model_override=override)
                            n_calls += 0 if res["cached"] else 1
                            rec.update(reply=res["reply"], latency_ms=res["latency_ms"], tokens_out=res["tokens_out"],
                                       model=res["model"], cached=res["cached"], prompt_sha256=sha256_text(p), prompt_chars=len(p))
                        rec["reply_chars"] = len(rec["reply"])
                        rec["reply_sha256"] = sha256_text(rec["reply"])
                        fh.write(json.dumps(rec) + "\n")
                        rows.append({k: v2 for k, v2 in rec.items() if k != "reply"})
    write_csv(path(c, "logs") / "replies.csv", rows)
    say(f"  {len(rows)} replies logged ({n_calls} new model calls, the rest from the cache).")
    done("python 04_src/06_fix_check.py")


if __name__ == "__main__":
    main()
