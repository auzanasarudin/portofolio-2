"""Rebuild everything in order: dataset, scenarios, stress tests, maintenance, prediction, database, web data."""
import subprocess, sys
from pathlib import Path
H = Path(__file__).resolve().parent
for f in ("simulate.py", "scenario.py", "inversion.py", "maintenance.py", "predictive.py", "build_web.py"):
    print("==", f, flush=True)
    subprocess.run([sys.executable, str(H / f)], check=True)
import kpi
kpi.build_db(kpi.DATA / "p001.db").close()
print("== DATA/p001.db built")
