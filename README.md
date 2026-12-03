# Board-aware error explanations from an offline code model (starter testbed)

Group 12, BSc Computer Science, KNUST. Supervisor: Dr. Eric Opoku Osei.
Baseline rebuilt: Santos, E. A., & Becker, B. A. (2024). Not the silver bullet: LLM-enhanced programming error
messages are ineffective in practice. UKICER 2024. https://doi.org/10.1145/3689535.3689554

Read every file in your student pack, in order, before you run anything here. Then follow Appendix A: Testbed Guide.

## Quick start (demo: synthetic data, offline mock model, no keys, no cost)

```
python -m venv .venv
# Windows: .venv\Scripts\activate      macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python 04_src/00_check_env.py
python run_demo.py            # or: bash run_demo.sh
python -m pytest -q
```

Every demo table and figure carries the watermark **SYNTHETIC DEMO DATA - not a result**. Demo numbers never go into
the proposal, the thesis or the paper. Delete them with `python 04_src/clean_demo.py` before the real run.

## Step table

| Step | Script | What it does | Output | Feeds |
|---|---|---|---|---|
| 0 | 00_check_env.py | Checks Python, packages, GCC, arduino-cli, Ollama, disk | screen | setup |
| 1 | 01_get_data.py | Fetches the Arduino built-in examples at run time, pins the SHA-256 | 02_data/raw (not committed) | audit set |
| 2 | 02_make_c_tasks.py | Writes the six rebuilt C tasks | 02_data/c_tasks | Table 1 |
| 3 | 03_build_audit_set.py | Builds the Arduino audit set (B and I), freezes the dev/test split | 02_data/audit | Table 2 |
| 4 | 04_compile.py | First error per item (GCC or arduino-cli) | 02_data/interim/diagnostics.csv | all |
| 5 | 05_explain.py | Replies of every rung (cached) | 05_experiments/logs/replies.* | Tables 1, 2 |
| 6 | 06_fix_check.py | Applies each fix and logs the raw check components | logs/fix_checks.csv | Tables 1, 2 |
| 7 | 07_ladder.py | Rebuild table, ladder, board-block test, offline positive control | tables/table1, table2 | RQ2 |
| 8 | 08_ratings_agreement.py | Rater agreement first, then mean ratings | tables/table_ratings.csv | RQ2 |
| 9 | 09_import_survey.py | Consent rule first, then attention, speed, duplicates | interim/survey_clean.csv | supporting |
| 10 | 10_import_station.py | Station logs, measure rows only | interim/attempts.csv | RQ1 |
| 11 | 11_trial_analysis.py | Weibull AFT, student bootstrap, Holm, TOST, supporting models | tables/table3 | RQ1 |
| 12 | 12_positive_control.py | Planted ratio 0.85: achieved power | logs/positive_control.json | RQ1 |
| 13 | 13_cost.py | Cost per reply and the enable decision per category | tables/table4 | RQ3 |
| 14 | 14_tables_from_logs.py | Markdown tables and the in-text numbers file | tables/*.md | paper |
| 15 | 15_figures.py | Figure 2 (time ratios) and Figure 3 (board block) | figures/ | paper |
| 16 | 16_integrity_report.py | Makes fabrication or careless collection visible | tables/integrity_report.csv | supervisor |
| 17 | 17_release.py | SHA-256 of every released file, licence table | release/ | release |
| - | latin_square.py | Counterbalanced session schedule | 02_data/human/schedule.csv | trial |
| - | make_demo_data.py | Synthetic data for the demo only | demo files | demo |

The one scorer is `04_src/scorer.py`. Every metric comes from the logs through it. Statistics live in `04_src/stats.py`.
All settings live in `03_configs/config.yaml`. Lines marked CHECK must be confirmed before the first real run.

## Owners (CHECK with your supervisor)

Emmanuel: model pipeline, prompts, scorer, statistics (owner of L4). Kojo: C tasks, audit set, fix checker, L1 to L3.
Samuel: station, device, cost runs. Clifford: ethics, instruments, raters, writing schedule.

## Rules

- Never commit private data: 00_admin, 02_data/human, 02_data/interim, caches with student code, consent forms, keys.
- No participant data goes to any AI service. The L6 comparator runs on audit sketches and C tasks only.
- API keys only in environment variables or notebook secrets.
- Never invent, copy, top up or edit data, logs or ratings.
- The repository is public while you build and analyse, private once results are final, and public again when the editor asks or at acceptance.

## Licences

Code: MIT. Rebuilt C tasks: CC BY 4.0 with credit to Santos & Becker (2024). Audit sketches: CC0. Prompt template:
from the authors' public repository (AGPL-3.0 code, prompt text quoted with credit, no code copied).
Qwen2.5-Coder 3B: qwen-research licence (VERIFY). Arduino examples: CC0 (VERIFY), fetched at run time, never committed.
