"""Make the counterbalanced session schedule before recruitment.

Six condition sequences (every order of L2, MAIN and EXPERT), each repeated for positions 4 to 6, as in the
baseline (Santos & Becker 2024, section 3.1). Ten students per sequence. Task order is shuffled per student
from the settings-file seed. Freeze the file once made: the schedule is part of the design.

Run:    python 04_src/latin_square.py
Output: 02_data/human/schedule.csv  (study IDs only, no names)
"""
import itertools
import random

from common import cfg, path, write_csv, say, done

TRIAL_TASKS = {  # six lab tasks for the trial (CHECK: the team picks them, three per category)
    "T1": "B", "T2": "B", "T3": "B", "T4": "I", "T5": "I", "T6": "I",
}


def schedule(c: dict) -> list[dict]:
    conds = c["study"]["trial_conditions"]
    seqs = list(itertools.permutations(conds))
    n = c["study"]["n_students"]
    rng = random.Random(c["seeds"]["latin_square"])
    rows = []
    for s in range(n):
        seq = seqs[s % len(seqs)]
        tasks = list(TRIAL_TASKS)
        rng.shuffle(tasks)
        for pos in range(6):
            rows.append({"student_id": f"S{s + 1:03d}", "position": pos + 1, "task_id": tasks[pos],
                         "category": TRIAL_TASKS[tasks[pos]], "condition": seq[pos % 3], "sequence": "-".join(seq)})
    return rows


def main() -> None:
    c = cfg()
    out = path(c, "human") / "schedule.csv"
    rows = schedule(c)
    write_csv(out, rows)
    say(f"  {len(rows)} attempts scheduled for {c['study']['n_students']} students in {len(set(r['sequence'] for r in rows))} sequences.")
    done("load the schedule into the station panel (Appendix B), or run make_demo_data.py in demo mode")


if __name__ == "__main__":
    main()
