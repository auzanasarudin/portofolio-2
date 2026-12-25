"""Put the CSV tables and result files into web/data.js so the pages also open from disk, without a server."""
import json, shutil
from pathlib import Path
from simulate import DATA, HERE, load_config
W = HERE / "web"
d = {n: (DATA / f"{n}.csv").read_text(encoding="utf-8") for n in ("shift_log", "stop_log", "finishing_log")}
for n in ("scenario", "inversion", "maintenance", "predictive"):
    d[n] = json.loads((DATA / f"{n}_results.json").read_text(encoding="utf-8"))
d["config"] = load_config()
import weldcost
d["joint"], d["cell"] = weldcost.JOINT, weldcost.CELL
(W / "data.js").write_text("window.P001_DATA=" + json.dumps(d, separators=(",", ":")) + ";\n", encoding="utf-8")
(W / "data").mkdir(exist_ok=True)
for n in ("shift_log", "stop_log", "finishing_log", "leg_size"):
    shutil.copy(DATA / f"{n}.csv", W / "data" / f"{n}.csv")
print("web/data.js", (W / "data.js").stat().st_size // 1024, "KB")
