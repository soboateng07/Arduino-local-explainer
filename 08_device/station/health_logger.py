"""Health logger for a station laptop: temperature, load, RAM and a throttling note. No user data, ever.

Run beside the panel during every bench day, alpha, beta and measurement session:
    python 08_device/station/health_logger.py --db 02_data/human/station.sqlite --station ST1 --every 30
    python 08_device/station/health_logger.py --db /tmp/t.sqlite --station ST1 --once     # one sample, for tests
Rows go to the 'health' table with the phase tag from phase.txt. They feed the cost and reliability notes only.
"""
from __future__ import annotations

import argparse
import os
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "04_src"))
from station_db import connect  # noqa: E402
from station_log import read_phase  # noqa: E402

FIELDS = ("ts", "phase", "station", "cpu_temp_c", "load_1m", "ram_used_mb", "note")


def _cpu_temp():
    try:
        import psutil
        temps = psutil.sensors_temperatures() if hasattr(psutil, "sensors_temperatures") else {}
        vals = [t.current for group in temps.values() for t in group if t.current]
        return round(max(vals), 1) if vals else None
    except Exception:
        return None


def _load():
    try:
        return round(os.getloadavg()[0], 2)
    except (AttributeError, OSError):
        try:
            import psutil
            return round(psutil.cpu_percent(interval=0.5) / 100 * (os.cpu_count() or 1), 2)
        except Exception:
            return None


def _ram_mb():
    try:
        import psutil
        return round(psutil.virtual_memory().used / 2**20, 1)
    except Exception:
        return None


def _throttle_note() -> str:
    base = pathlib.Path("/sys/devices/system/cpu/cpu0/cpufreq")
    try:
        cur = int((base / "scaling_cur_freq").read_text())
        mx = int((base / "cpuinfo_max_freq").read_text())
        return "possible throttling" if cur < 0.6 * mx else ""
    except Exception:
        return "frequency not readable"


def sample(station: str, phase: str) -> dict:
    return {"ts": time.time(), "phase": phase, "station": station, "cpu_temp_c": _cpu_temp(),
            "load_1m": _load(), "ram_used_mb": _ram_mb(), "note": _throttle_note()}


def write(con, row: dict) -> None:
    con.execute("INSERT INTO health VALUES (?,?,?,?,?,?,?)", tuple(row[k] for k in FIELDS))
    con.commit()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--station", required=True)
    ap.add_argument("--every", type=int, default=30, help="seconds between samples")
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    con = connect(a.db)
    while True:
        write(con, sample(a.station, read_phase()))
        if a.once:
            break
        time.sleep(a.every)


if __name__ == "__main__":
    main()
