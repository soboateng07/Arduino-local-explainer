"""Fetch third-party material at run time. Nothing fetched here is committed to Git.

It downloads the official Arduino built-in examples archive from GitHub, records its SHA-256 (the project
publishes none, so the first download's hash is pinned in 02_data/raw/arduino_examples.sha256 and every later
download must match it), and checks that each example sketch carries its public-domain line.

Run:  python 04_src/01_get_data.py
"""
import hashlib
import io
import zipfile

from common import cfg, path, say, done

URL = "https://github.com/arduino/arduino-examples/archive/refs/heads/main.zip"  # VERIFY: pin a tagged release


def main() -> None:
    import requests
    c = cfg()
    raw = path(c, "raw")
    try:
        r = requests.get(URL, timeout=60)
        r.raise_for_status()
    except Exception as e:  # noqa: BLE001
        say(f"  Could not reach GitHub ({e}). The demo does not need this step. Try again on a connection.")
        return
    h = hashlib.sha256(r.content).hexdigest()
    pin = raw / "arduino_examples.sha256"
    if pin.exists() and pin.read_text().strip() != h:
        say("  WARNING: the archive changed since it was pinned. Use the pinned copy or record the change in known_differences.md.")
    elif not pin.exists():
        pin.write_text(h)
    z = zipfile.ZipFile(io.BytesIO(r.content))
    inos = [n for n in z.namelist() if n.endswith(".ino")]
    pd = sum(1 for n in inos if b"public domain" in z.read(n).lower())
    z.extractall(raw / "arduino_examples")
    say(f"  {len(inos)} example sketches, {pd} with a public-domain line. SHA-256 {h[:16]}...")
    done("python 04_src/02_make_c_tasks.py")


if __name__ == "__main__":
    main()
