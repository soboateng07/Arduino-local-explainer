"""Set the station phase and record why. Run it at each gate, never during a session.

    python 08_device/station/set_phase.py beta "G3 signed by supervisor on 2027-03-01"
Writes phase.txt and adds a line to 08_device/records/phase_changes.csv.
"""
import csv
import datetime
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
LOG = HERE.parent / "records" / "phase_changes.csv"

if len(sys.argv) != 3 or sys.argv[1] not in ("alpha", "beta", "measure"):
    raise SystemExit('Use: python set_phase.py alpha|beta|measure "reason, with the gate and date"')
old = (HERE / "phase.txt").read_text(encoding="utf-8").strip()
(HERE / "phase.txt").write_text(sys.argv[1] + "\n", encoding="utf-8")
new_file = not LOG.exists()
with open(LOG, "a", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    if new_file:
        w.writerow(["when", "from", "to", "reason"])
    w.writerow([datetime.datetime.now().isoformat(timespec="seconds"), old, sys.argv[1], sys.argv[2]])
print(f"Phase is now {sys.argv[1]}. Logged in records/phase_changes.csv.")
