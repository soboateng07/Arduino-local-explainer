"""SQLite schema for station logs. The station software (08_device) writes here, and analysis reads here.
Every row carries a phase tag (alpha, beta or measure). Only 'measure' rows can reach results.
"""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS attempts (
  attempt_id     TEXT PRIMARY KEY,
  student_id     TEXT NOT NULL,      -- study ID only, never a name or index number
  task_id        TEXT NOT NULL,
  category       TEXT NOT NULL,      -- B or I
  condition      TEXT NOT NULL,      -- L2, MAIN or EXPERT
  position       INTEGER NOT NULL,   -- 1 to 6
  phase          TEXT NOT NULL,      -- alpha, beta or measure
  t_start        REAL NOT NULL,      -- seconds since epoch, editor opened
  t_end          REAL NOT NULL,      -- fix accepted, skip pressed or time-out
  outcome        TEXT NOT NULL,      -- fixed, skipped or timeout
  compile_events INTEGER NOT NULL,
  help_calls     INTEGER NOT NULL,
  build_version  TEXT NOT NULL       -- frozen station build tag
);
CREATE TABLE IF NOT EXISTS health (
  ts REAL, phase TEXT, station TEXT, cpu_temp_c REAL, load_1m REAL, ram_used_mb REAL, note TEXT
);
"""


def connect(db_path):
    con = sqlite3.connect(db_path)
    con.executescript(SCHEMA)
    return con
