"""One client for every model call: offline mock, local Ollama, or an OpenAI-compatible API (L6 only).

Every reply is cached on disk, keyed on model, digest, temperature, token cap, system message,
prompt and run tag, so stopped runs resume and repeats cost nothing. Never delete the cache:
it is the record of what each condition showed.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import time

from common import cfg, path, sha256_text


class Client:
    def __init__(self, which: str = "model"):
        self.c = cfg()
        self.which = which
        self.cache = path(self.c, "cache")

    def _key(self, model: str, digest: str, prompt: str, run_tag: str) -> str:
        m = self.c["model"]
        blob = json.dumps([model, digest, m["temperature"], m["num_predict"], m["system"], prompt, run_tag])
        return sha256_text(blob)

    def ask(self, prompt: str, run_tag: str, truth: dict | None = None, model_override: dict | None = None) -> dict:
        """Return {'reply', 'latency_ms', 'tokens_out', 'model', 'cached'}. 'truth' is read by the mock only."""
        m = self.c["model"]
        name = (model_override or {}).get("name", m["name"])
        digest = (model_override or {}).get("digest", m["digest"])
        backend = "api" if self.which == "l6" else m["backend"]
        if self.c["mode"] == "demo":
            backend = "mock"
        key = self._key(f"{backend}:{name}", digest, prompt, run_tag)
        f = self.cache / f"{key}.json"
        if f.exists():
            rec = json.loads(f.read_text(encoding="utf-8"))
            rec["cached"] = True
            return rec
        t0 = time.perf_counter()
        if backend == "mock":
            reply, tokens = mock_reply(self.c, prompt, run_tag, truth or {})
        elif backend == "ollama":
            reply, tokens = self._ollama(name, prompt)
        elif backend == "api":
            reply, tokens = self._api(prompt)
        else:
            raise ValueError(f"unknown backend {backend}")
        rec = {"reply": reply, "latency_ms": round((time.perf_counter() - t0) * 1000, 1), "tokens_out": tokens,
               "model": f"{backend}:{name}", "digest": digest, "run_tag": run_tag, "date": time.strftime("%Y-%m-%d")}
        f.write_text(json.dumps(rec), encoding="utf-8")
        rec["cached"] = False
        return rec

    def _ollama(self, name: str, prompt: str):
        import requests
        m = self.c["model"]
        body = {"model": name, "stream": False,
                "options": {"temperature": m["temperature"], "num_predict": m["num_predict"], "num_ctx": m["num_ctx"]},
                "messages": [{"role": "system", "content": m["system"]}, {"role": "user", "content": prompt}]}
        for attempt in range(3):
            try:
                r = requests.post(m["url"], json=body, timeout=m["timeout_s"])
                r.raise_for_status()
                js = r.json()
                return js["message"]["content"], js.get("eval_count")
            except Exception as e:  # noqa: BLE001
                if attempt == 2:
                    raise SystemExit(f"Ollama call failed: {e}. Is Ollama running? Try: ollama serve")
                time.sleep(2)

    def _api(self, prompt: str):
        import requests
        a = self.c["l6_api"]
        key = os.environ.get(a["key_env"])
        if not key:
            raise SystemExit(f"Set the environment variable {a['key_env']} first (never put the key in a file).")
        body = {"model": a["model"], "temperature": 0, "max_tokens": self.c["model"]["num_predict"],
                "messages": [{"role": "system", "content": self.c["model"]["system"]}, {"role": "user", "content": prompt}]}
        r = requests.post(a["base_url"].rstrip("/") + "/chat/completions", json=body,
                          headers={"Authorization": f"Bearer {key}"}, timeout=120)
        r.raise_for_status()
        js = r.json()
        return js["choices"][0]["message"]["content"], (js.get("usage") or {}).get("completion_tokens")


def _u(*parts) -> float:
    h = hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()
    return int(h[:12], 16) / float(16 ** 12)


def _first_diff_line(buggy: str, fixed: str):
    b, f = buggy.splitlines(), fixed.splitlines()
    for i in range(max(len(b), len(f))):
        if i >= len(b) or i >= len(f) or b[i] != f[i]:
            return i + 1, (f[i] if i < len(f) else "")
    return 1, f[0] if f else ""


def mock_reply(c: dict, prompt: str, run_tag: str, truth: dict):
    """Offline mock for the demo: answers from the hidden truth with realistic noise. Costs nothing."""
    rung = truth.get("rung", "MAIN")
    cat = truth.get("category", "I")
    p_ok = c["demo"]["mock_success"].get(rung, {"B": 0.5, "I": 0.5})[cat]
    ok = _u(truth.get("item"), rung, run_tag, c["seeds"]["demo"]) < p_ok
    buggy, fixed = truth.get("code", ""), truth.get("fix_code", "")
    rng = random.Random(_u(truth.get("item"), rung))
    filler = " ".join(["This message means the compiler could not continue."] * rng.randint(1, 4))
    if rung in ("MAIN", "L5_matched", "L5_board_no_code", "REGIME_7B", "MAIN_DEGRADED"):
        line, text = _first_diff_line(buggy, fixed)
        if len(buggy.splitlines()) > len(fixed.splitlines()):
            text = ""  # an inserted bad line: the fix deletes it
        if not ok:
            text = buggy.splitlines()[line - 1] if 0 < line <= len(buggy.splitlines()) else ""
        reply = json.dumps({"cause": "MOCK cause.", "explanation": "MOCK explanation. " + filler[:120],
                            "hint": "MOCK hint.", "fix_line": line, "fix_text": text})
        return reply, len(reply) // 4
    if rung == "L5_error_only":
        if ok:
            line, text = _first_diff_line(buggy, fixed)
            reply = f"MOCK explanation. {filler} Change line {line} to:\n```\n{text}\n```"
        else:
            reply = f"MOCK explanation. {filler}"
        return reply, len(reply) // 4
    code = fixed if ok else buggy
    reply = f"MOCK explanation. {filler}\n\nHere is the corrected code:\n```\n{code}```\n"
    return reply, len(reply) // 4
