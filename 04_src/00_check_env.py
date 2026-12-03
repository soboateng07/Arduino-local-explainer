"""Check your machine before anything else. It never prints the value of a key, only whether it is set.

Run:  python 04_src/00_check_env.py
"""
import importlib
import os
import platform
import pathlib
import shutil
import sys

from common import cfg, ROOT

c = cfg()
print(f"Python {platform.python_version()} on {platform.system()} {platform.machine()}  (need 3.10 or newer)")
ok = sys.version_info >= (3, 10)
for pkg in ("numpy", "pandas", "scipy", "sklearn", "statsmodels", "lifelines", "matplotlib", "yaml", "requests"):
    try:
        importlib.import_module(pkg)
        print(f"  [ok] {pkg}")
    except ImportError:
        ok = False
        print(f"  [missing] {pkg}  ->  pip install -r requirements.txt")
for tool, why in ((c["compiler"]["gcc"], "C tasks (rebuild)"), (c["compiler"]["arduino_cli"], "Arduino sketches (real mode)"), ("ollama", "local model (real mode)")):
    print(f"  [{'ok' if shutil.which(tool) else 'not found'}] {tool}: {why}")
du = shutil.disk_usage(ROOT)
print(f"Free disk: {du.free / 1e9:.1f} GB (the 3B model needs about 2 GB)")
try:
    import psutil  # optional
    ram = psutil.virtual_memory().total / 2**30
    print(f"RAM: {ram:.1f} GB ({'ok' if ram >= 7.5 else 'under 8 GB: not fit for a station laptop (Appendix B, design change 3)'})")
except ImportError:
    print("RAM: install psutil to see it (optional)")
flags = ""
try:
    flags = pathlib.Path("/proc/cpuinfo").read_text()
except OSError:
    pass
if flags:
    print(f"CPU AVX2: {'yes' if 'avx2' in flags else 'NO: Ollama expects AVX2 (Appendix B, design change 3)'}")
else:
    print("CPU AVX2: not readable here. On Windows check the CPU model online (Appendix B, design change 3)")
key = c["l6_api"]["key_env"]
print(f"L6 API key ({key}) set: {'yes' if os.environ.get(key) else 'no (only needed for L6 in real mode)'}")
print(f"Mode: {c['mode']}")
print("Next: bash run_demo.sh   (or: python run_demo.py)" if ok else "Fix the missing items above, then run this check again.")
