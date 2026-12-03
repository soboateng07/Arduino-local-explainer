# Falsification log

Fixed before any data exist. Every change after this date needs the supervisor's signature and a dated line below.

## Pre-committed settings (also in 03_configs/config.yaml)
- Margin, trial: time ratio 0.85, equivalence bounds 0.85 to 1.18. Anchor: instructor decision question, week 1 (CHECK). Cross-check: baseline Table 1 differences of 15.08 s and 28.61 s.
- Margin, offline: 10 percentage points of correct-fix rate (ASSUMPTION). Checked in week 2 against the spread of the three prompt variants on the development split.
- Primary test: Weibull AFT on time to a working fix, skips and time-outs censored, student cluster bootstrap.
- Test family (trial): MAIN vs L2, EXPERT vs L2, MAIN vs EXPERT, Holm. Test family (offline): MAIN vs every rung, Holm.
- Outcome classes from the 90% interval: gain (wholly below 0.85), equivalent (inside 0.85 to 1.18), worse (wholly above 1.18), inconclusive (crosses a bound).
- Pre-committed negative control: the board block is expected to be equivalent on category I.
- Decision rule per category (13_cost.py): ENABLE MODEL, ENABLE TABLE or KEEP OFF.

## Pre-committed outcome rows
| Result | Claim | Working title |
|---|---|---|
| Gain | The local explainer shortens fixes by at least the decision margin | An Offline Board-Aware Code Model Shortens Novice Arduino Fixes |
| Equivalent | No saving large enough to change the instructor's decision | Equivalent, Not Faster: Offline Error Explanations in a Ghanaian Arduino Lab |
| Inconclusive | 360 attempts cannot settle it. Reported with the interval and achieved power | What 360 Timed Fixes Can and Cannot Show About Offline Error Explanations |
| Worse | The explainer slows novices, so instructors should keep it off | When Offline AI Explanations Slow Novice Arduino Debugging |

## Forbidden after results
Re-running seeds or splits until the verdict moves. Changing the metric, threshold, test, family or margin. Dropping a comparator or a category where the model loses. Re-tuning the main model. Writing "no difference" for an inconclusive result.

## Dated log (attempts, failures, changes)
| Date | Who | What happened | Supervisor |
|---|---|---|---|
| | | | |
