"""Read the station database and keep only 'measure' rows (alpha and beta rows never reach results).

Run:    python 04_src/10_import_station.py
Output: 02_data/interim/attempts.csv  (PRIVATE in real mode: study IDs only, never pushed)
"""
import sqlite3

from common import cfg, path, write_csv, say, done


def load_measure_rows(db) -> list[dict]:
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    rows = [dict(r) for r in con.execute("SELECT * FROM attempts WHERE phase = 'measure' ORDER BY attempt_id")]
    n_other = con.execute("SELECT COUNT(*) FROM attempts WHERE phase != 'measure'").fetchone()[0]
    con.close()
    return rows, n_other


def main() -> None:
    c = cfg()
    db = path(c, "station_db")
    if not db.exists():
        raise SystemExit("No station database yet. In demo mode run make_demo_data.py. In real mode copy it from the stations (Appendix B).")
    rows, n_other = load_measure_rows(db)
    cap = c["study"]["cap_s"]
    out = []
    for r in rows:
        t = min(r["t_end"] - r["t_start"], cap)
        out.append({"attempt_id": r["attempt_id"], "student_id": r["student_id"], "task_id": r["task_id"], "category": r["category"],
                    "condition": r["condition"], "position": r["position"], "time_s": round(t, 2),
                    "fixed": int(r["outcome"] == "fixed"), "outcome": r["outcome"], "compile_events": r["compile_events"], "help_calls": r["help_calls"]})
    write_csv(path(c, "interim") / "attempts.csv", out)
    say(f"  {len(out)} measure attempts kept. {n_other} alpha or beta rows left out, as the protocol requires.")
    done("python 04_src/11_trial_analysis.py")


if __name__ == "__main__":
    main()
