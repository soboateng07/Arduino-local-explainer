# 08_device

Station files. Part of **Appendix B: Device Build and Field Test Guide**. Read Appendix B before you use them.

| Folder | What it holds |
|---|---|
| `station/` | `station_log.py` (the only way to write attempt rows), `health_logger.py` (temperature, load, RAM, no user data), `set_phase.py` and `phase.txt`, `panel_start.py` (start checks, the team adds the panel) |
| `services/linux/` | systemd user units that start the health logger and the panel at login |
| `services/windows/` | `start_station.py` for Task Scheduler (trigger: at log on). No .bat file, so the pack passes email filters |
| `blink_check/` | The G1 chain check sketch (Blink) |
| `records/` | Forms A1, A2, A3, A5, A7, A8, A9, A10 and `versions.csv`. Fill them as you go and commit them |

Rules:
- Every row carries a phase tag (alpha, beta or measure). Only measure rows reach results (04_src/10_import_station.py).
- Change the phase only at a gate, with `set_phase.py` and a reason. Never during a session.
- Measure rows need a frozen build tag. The logger refuses a dev build.
- The station database stays in `02_data/human/` and is never pushed.
- Never invent, edit or top up device logs.

Tests: `pytest -q tests/test_device.py`.
