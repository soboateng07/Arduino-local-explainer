"""Shared helpers: settings, paths, logging, hashing. Every script imports this."""
from __future__ import annotations

import csv
import hashlib
import json
import os
import pathlib
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
WATERMARK = "SYNTHETIC DEMO DATA - not a result"


def cfg() -> dict:
    with open(ROOT / "03_configs" / "config.yaml", encoding="utf-8") as fh:
        c = yaml.safe_load(fh)
    env_mode = os.environ.get("STUDY_MODE")
    if env_mode:
        c["mode"] = env_mode
    if c["mode"] == "demo":
        c["model"]["backend"] = "mock"
        c["l6_api"]["enabled"] = False
    return c


def path(c: dict, key: str) -> pathlib.Path:
    p = ROOT / c["paths"][key]
    if key not in ("station_db",):
        p.mkdir(parents=True, exist_ok=True)
    else:
        p.parent.mkdir(parents=True, exist_ok=True)
    return p


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def write_csv(p: pathlib.Path, rows: list[dict]) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        p.write_text("", encoding="utf-8")
        return
    keys = list(rows[0].keys())
    for r in rows[1:]:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(p, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def read_csv(p: pathlib.Path) -> list[dict]:
    with open(p, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def items(c: dict, split: str) -> list[dict]:
    """Return evaluation items: 'c' for the six C tasks, 'dev' or 'test' for the audit set."""
    base = path(c, "c_tasks") if split == "c" else path(c, "audit") / split
    out = []
    for d in sorted(p for p in base.iterdir() if p.is_dir()):
        meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
        src = d / meta["file"]
        meta["dir"] = str(d)
        meta["code"] = src.read_text(encoding="utf-8")
        meta["fix_code"] = (d / meta["fix_file"]).read_text(encoding="utf-8")
        out.append(meta)
    return out


def say(msg: str) -> None:
    print(msg, flush=True)


def done(next_step: str) -> None:
    print(f"Done. Next: {next_step}", flush=True)


def is_demo(c: dict) -> bool:
    return c["mode"] == "demo"


def fail(msg: str) -> None:
    print(f"STOP: {msg}", file=sys.stderr)
    sys.exit(1)
