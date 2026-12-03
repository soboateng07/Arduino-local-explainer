"""Station logger: the only way station software writes attempt rows.

Every row carries a phase tag (alpha, beta or measure), read from 08_device/station/phase.txt.
Only measure rows reach results (04_src/10_import_station.py). A measure row needs a frozen build tag.
The logger refuses anything that looks like an index number or a name in the student ID.

Use from the station panel (the team builds the panel in month 2):
    from station_log import Station
    st = Station(db_path, station_id="ST1", build_version="v1.0-frozen")
    st.log_attempt(attempt_id=..., student_id="S001", task_id="T3", category="B", condition="MAIN",
                   position=2, t_start=..., t_end=..., outcome="fixed", compile_events=4, help_calls=0)
"""
from __future__ import annotations

import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "04_src"))
from station_db import connect  # noqa: E402

PHASES = ("alpha", "beta", "measure")
OUTCOMES = ("fixed", "skipped", "timeout")
HERE = pathlib.Path(__file__).resolve().parent
PHASE_FILE = HERE / "phase.txt"


def read_phase(phase_file: pathlib.Path = PHASE_FILE) -> str:
    phase = phase_file.read_text(encoding="utf-8").strip().lower()
    if phase not in PHASES:
        raise ValueError(f"phase.txt says '{phase}'. Use alpha, beta or measure (set_phase.py).")
    return phase


def check_study_id(sid: str) -> None:
    if not re.fullmatch(r"[A-Z]{1,3}\d{1,4}", sid or ""):
        raise ValueError("Student ID must be a study ID such as S001. Never a name or an index number.")


class Station:
    def __init__(self, db_path, station_id: str, build_version: str, phase: str | None = None):
        self.phase = phase if phase is not None else read_phase()
        if self.phase not in PHASES:
            raise ValueError(f"Unknown phase '{self.phase}'. Use alpha, beta or measure.")
        if self.phase == "measure" and (not build_version or build_version.lower().startswith(("dev", "check"))):
            raise ValueError("Measure rows need a frozen build tag (for example v1.0-frozen), never a dev build.")
        self.station_id = station_id
        self.build_version = build_version
        self.con = connect(db_path)

    def log_attempt(self, *, attempt_id, student_id, task_id, category, condition, position,
                    t_start, t_end, outcome, compile_events, help_calls) -> None:
        check_study_id(student_id)
        if category not in ("B", "I"):
            raise ValueError("category must be B or I")
        if outcome not in OUTCOMES:
            raise ValueError(f"outcome must be one of {OUTCOMES}")
        if t_end < t_start:
            raise ValueError("t_end is before t_start: check the station clock")
        self.con.execute("INSERT INTO attempts VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                         (attempt_id, student_id, task_id, category, condition, int(position), self.phase,
                          float(t_start), float(t_end), outcome, int(compile_events), int(help_calls), self.build_version))
        self.con.commit()

    def close(self) -> None:
        self.con.close()
