"""Device folder checks (Appendix B): phase tag, frozen build, no user data in health rows, filled records."""
import csv
import importlib.util
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEV = ROOT / "08_device"
sys.path.insert(0, str(DEV / "station"))
import health_logger  # noqa: E402
from station_db import connect  # noqa: E402
from station_log import Station, read_phase  # noqa: E402


def _import_station():
    spec = importlib.util.spec_from_file_location("imp", ROOT / "04_src" / "10_import_station.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _row(i, sid="S001", **kw):
    r = dict(attempt_id=f"A{i}", student_id=sid, task_id="T1", category="B", condition="MAIN", position=1,
             t_start=100.0, t_end=160.0, outcome="fixed", compile_events=2, help_calls=0)
    r.update(kw)
    return r


def test_phase_file_is_valid():
    assert read_phase() in ("alpha", "beta", "measure")


def test_unknown_phase_refused(tmp_path):
    with pytest.raises(ValueError):
        Station(tmp_path / "s.sqlite", "ST1", "v1.0-frozen", phase="test")


def test_measure_needs_frozen_build(tmp_path):
    with pytest.raises(ValueError):
        Station(tmp_path / "s.sqlite", "ST1", "dev-0.3", phase="measure")


@pytest.mark.parametrize("bad", ["9004823", "Kofi Mensah", "S9004823", ""])
def test_names_and_index_numbers_refused(tmp_path, bad):
    st = Station(tmp_path / "s.sqlite", "ST1", "dev", phase="alpha")
    with pytest.raises(ValueError):
        st.log_attempt(**_row(1, sid=bad))


def test_only_measure_rows_reach_results(tmp_path):
    db = tmp_path / "s.sqlite"
    a = Station(db, "ST1", "dev", phase="alpha")
    a.log_attempt(**_row(1))
    a.close()
    b = Station(db, "ST1", "dev", phase="beta")
    b.log_attempt(**_row(2))
    b.close()
    m = Station(db, "ST1", "v1.0-frozen", phase="measure")
    m.log_attempt(**_row(3))
    m.close()
    rows, n_other = _import_station().load_measure_rows(db)
    assert [r["attempt_id"] for r in rows] == ["A3"] and n_other == 2


def test_health_rows_hold_no_user_data(tmp_path):
    db = tmp_path / "s.sqlite"
    con = connect(db)
    s = health_logger.sample("ST1", "alpha")
    assert set(s) == set(health_logger.FIELDS)
    assert not {"student_id", "code", "reply", "name"} & set(s)
    health_logger.write(con, s)
    assert con.execute("SELECT COUNT(*) FROM health WHERE phase='alpha'").fetchone()[0] == 1


def test_records_filled():
    reg = list(csv.DictReader(open(DEV / "records" / "A10_local_data_use_register.csv", encoding="utf-8")))
    assert {r["kind"][0] for r in reg} == {"S", "U", "L"}
    assert all(r["only_role"] and r["never_used_for"] for r in reg)
    req = list(csv.DictReader(open(DEV / "records" / "A3_requirements_to_tests.csv", encoding="utf-8")))
    assert all(r["type"] in "FPWESC" and r["test_id"] for r in req)
    gates = [r["gate"] for r in csv.DictReader(open(DEV / "records" / "A8_gate_signoff.csv", encoding="utf-8"))]
    assert gates == ["G0", "G1", "G2", "G3", "G4"]


def test_service_files_point_at_real_scripts():
    for f in list((DEV / "services").rglob("*.service")) + list((DEV / "services").rglob("start_station.py")):
        text = f.read_text(encoding="utf-8").replace("\\", "/")
        for script in ("health_logger.py", "panel_start.py"):
            if script in text:
                assert (DEV / "station" / script).exists()


BLOCKED = {"ade", "adp", "apk", "appx", "appxbundle", "bat", "cab", "chm", "cmd", "com", "cpl", "diagcab", "diagcfg",
           "diagpkg", "dll", "dmg", "ex", "ex_", "exe", "hta", "img", "ins", "iso", "isp", "jar", "jnlp", "js", "jse",
           "lib", "lnk", "mde", "mjs", "msc", "msi", "msix", "msixbundle", "msp", "mst", "nsh", "pif", "ps1", "scr",
           "sct", "shb", "sys", "vb", "vbe", "vbs", "vhd", "vxd", "wsc", "wsf", "wsh", "xll"}


def test_no_email_blocked_file_types():
    skip = {".venv", "venv", ".git", "__pycache__"}
    bad = [str(f.relative_to(ROOT)) for f in ROOT.rglob("*")
           if f.is_file() and not skip & set(f.relative_to(ROOT).parts) and f.suffix.lstrip(".").lower() in BLOCKED]
    assert not bad, f"Email filters (Gmail) block these types, even inside a zip: {bad}"
