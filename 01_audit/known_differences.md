# Known differences from the baseline and from the matched comparator

| # | Difference | Why | Effect on comparison |
|---|---|---|---|
| 1 | Qwen2.5-Coder 3B (local) instead of gpt-4-0613 | Offline lab laptops, no paid service (MODEL SCALE override) | L4 is a scaled rebuild. Compared at output level only |
| 2 | Tasks 1 and 3 to 6 re-written from the baseline's descriptions (section 3.2). Task 2 rebuilt from Figure 1c | The paper prints only task 2 | Diagnostics may differ in wording. Task 2 matches Figure 1a exactly on GCC 13.3 |
| 3 | GCC 13.3 here, GCC 13.2.0 in the baseline | Machine version | Task 2 first error identical. Recheck on the lab laptops |
| 4 | Arduino sketches use the AVR core's own compiler | The Arduino toolchain | Stock-message wording differs from GCC 13 (context difference, not a defect) |
| 5 | Human times are not rebuilt | New students cannot reproduce old times | The trial is new evidence, not a rebuild |
| 6 | Main model reply is JSON (cause, explanation, hint, fix line), the baseline reply was free text with full code | Shorter reply (cognitive load) and an automatic fix check | Format differs between L4 and MAIN. The board-context claim is read only from MAIN against L5_matched |
| 7 | MAIN prompt is longer than L5_matched (the board block) | It is the component under test | Logged per reply (prompt_chars in replies.csv) |
| 8 | Supporting fix-rate and help-call models use GEE (exchangeable, by student) instead of mixed models | Stable with few events in statsmodels | Population-averaged instead of subject-specific estimates. Supporting only |
| 9 | Offline fix check for sketches: compile plus exact match to the reference, or a board run when available | No board for every offline reply | Replies that compile but differ go to instructor review (needs_review count) |
| 10 | The skip and time-out censoring rule | Fixes the survivor bias in the baseline (teardown flag F3) | Baseline-style successes-only model kept as supporting |
