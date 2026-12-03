"""Release checklist: SHA-256 of every file that will be released, and the licence of each kind of file.
It refuses to list private folders. Tag the release in Git after this passes (Appendix A, A6).

Run:    python 04_src/17_release.py
Output: release/SHA256SUMS, release/LICENCES.md
"""
from common import ROOT, cfg, sha256_file, say, done

PRIVATE = ("00_admin", "02_data/human", "02_data/raw", "02_data/interim", "05_experiments/cache", ".git", "release", ".venv", "__pycache__")
LICENCES = [
    ("04_src, tests, notebooks, run_demo.*", "MIT (see LICENSE)"),
    ("02_data/c_tasks", "Rebuilt by the team from Santos & Becker (2024), section 3.2. CC BY 4.0, with credit"),
    ("02_data/audit", "Team-written base sketches and mutations, CC0"),
    ("02_data/expert", "Written by KNUST lab instructors for this study, CC BY 4.0 (CHECK with the authors)"),
    ("Model replies in 05_experiments/logs", "Generated with Qwen2.5-Coder under the qwen-research licence: publish only if its terms allow (VERIFY), otherwise hashes only"),
    ("06_results", "CC BY 4.0"),
    ("Arduino built-in examples (fetched at run time, never committed)", "CC0 (VERIFY in the arduino-examples LICENSE.txt)"),
]


def main() -> None:
    cfg()
    rel = ROOT / "release"
    rel.mkdir(exist_ok=True)
    lines = []
    for p in sorted(ROOT.rglob("*")):
        rp = p.relative_to(ROOT).as_posix()
        if p.is_file() and not any(rp.startswith(x) or f"/{x}" in f"/{rp}" for x in PRIVATE):
            lines.append(f"{sha256_file(p)}  {rp}")
    (rel / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")
    md = ["# Licence check", "", "| Files | Licence |", "|---|---|"] + [f"| {a} | {b} |" for a, b in LICENCES]
    md += ["", "Private and never released: " + ", ".join(PRIVATE[:5]) + "."]
    (rel / "LICENCES.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    say(f"  {len(lines)} files hashed into release/SHA256SUMS. Licence table in release/LICENCES.md.")
    done("git tag -a v1.0 -m 'release' (see Appendix A, section A6)")


if __name__ == "__main__":
    main()
