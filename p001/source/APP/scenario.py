"""Three ways to answer 'what is this improvement worth?', compared against each other.

naive   : recovered cell minutes x cell rate. Ignores finishing. This is what most Pareto charts imply.
capped  : same data, but system output = min(cells, finishing).
DES     : paired simulation runs, same random numbers with and without the change.
"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean, stdev
sys.path.insert(0, str(Path(__file__).resolve().parent))
from simulate import load_config, simulate, apply_options, summary, DATA
from kpi import read

T975 = {19: 2.093, 29: 2.045, 39: 2.023}


def estimate(shifts, stops, fin, option, cfg):
    """Naive and capped estimates from the logs only. Parts per 30-day dataset."""
    pot0 = pot1 = naive = margin = parts = 0
    for c in sorted({r["cell"] for r in shifts}):
        rs = [r for r in shifts if r["cell"] == c]
        S = lambda k: sum(r[k] for r in rs)
        run, ppt, out = S("run_min"), S("planned_production_min"), S("total_count") - S("scrap")
        blocked = sum(x["duration_min"] for x in stops if x["cell"] == c and x["category"].startswith("Blocked"))
        cat = sum(x["duration_min"] for x in stops if x["cell"] == c and x["category"] == option["target"])
        own, save = S("downtime_min") - blocked, cat * option["reduction"]
        rate = out / run
        pot0 += rate * ppt * run / (run + own)
        pot1 += rate * ppt * run / (run + own - save)
        naive += save * out / (ppt)            # observed output per planned minute
        margin += out * cfg["contribution_margin_usd"][c]
        parts += out
    F = lambda k: sum(r[k] for r in fin)
    busy = F("planned_production_min") - F("starved_min")
    fout = F("finished_A") + F("finished_B")
    cap0 = cap1 = fout / busy * F("planned_production_min")
    if option["target"] == "FINISHING":
        # only run time shrinks; breakdowns follow run time, so both scale together
        cap1 = cap0 / (1 - option["reduction"])
        naive = 0.0
    return {"naive": naive, "capped": min(pot1, cap1) - min(pot0, cap0), "margin_per_part": margin / parts,
            "cells_potential": pot0, "finishing_capacity": cap0}


def _pair(a):
    cfg, keys, seed = a
    b, s = summary(simulate(cfg, seed)), summary(simulate(apply_options(cfg, keys), seed))
    m = cfg["contribution_margin_usd"]
    d = {c: s["finished_" + c] - b["finished_" + c] for c in "AB"}
    return d["A"] + d["B"], d["A"] * m["A"] + d["B"] * m["B"], b["finished"]


def des(cfg, keys, seeds, pool):
    r = list(pool.map(_pair, [(cfg, keys, s) for s in seeds]))
    n = len(r)
    ci = lambda v: T975[n - 1] * stdev(v) / n ** 0.5
    parts, money = [x[0] for x in r], [x[1] for x in r]
    return {"parts": mean(parts), "parts_ci": ci(parts), "margin_usd": mean(money), "margin_ci": ci(money), "base": mean(x[2] for x in r)}


def economics(cfg, keys, margin_30d, ci=0.0):
    f = cfg["horizon"]["annual_production_days"] / cfg["horizon"]["days"]
    one = sum(cfg["options"][k]["one_off_usd"] for k in keys)
    rec = sum(cfg["options"][k]["recurring_usd_per_year"] for k in keys)
    net = margin_30d * f - rec
    return {"gross_per_year": margin_30d * f, "net_per_year": net, "net_ci": ci * f, "first_year": net - one,
            "payback_months": one / net * 12 if net > 0 else None}


if __name__ == "__main__":
    cfg = load_config()
    shifts, stops, fin = read("shift_log"), read("stop_log"), read("finishing_log")
    seeds = range(9001, 9041)          # never used while building the model or dataset
    out = {"label": cfg["label"], "replications": len(seeds), "options": [], "sweep": []}
    with ProcessPoolExecutor() as pool:
        for keys in (["O1"], ["O2"], ["O3"], ["O4"], ["O1", "O4"], ["O3", "O4"], ["O1", "O3", "O4"]):
            d = des(cfg, keys, seeds, pool)
            row = {"keys": keys, "name": " + ".join(cfg["options"][k]["name"] for k in keys), "des": d,
                   "economics": economics(cfg, keys, d["margin_usd"], d["margin_ci"])}
            if len(keys) == 1:
                e = estimate(shifts, stops, fin, cfg["options"][keys[0]], cfg)
                row["estimate"] = e
                row["naive_economics"] = economics(cfg, keys, e["naive"] * e["margin_per_part"])
            out["options"].append(row)
        # When does the Pareto answer become right? Vary finishing speed only.
        for k in (0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2):
            c = json.loads(json.dumps(cfg))
            for p in c["finishing"]["cycle_min"]:
                c["finishing"]["cycle_min"][p] *= k
            d = des(c, ["O1"], seeds, pool)
            out["sweep"].append({"finishing_cycle_factor": k, "o1_parts": d["parts"], "ci": d["parts_ci"], "base": d["base"]})
    (DATA / "scenario_results.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    e0 = out["options"][0]["estimate"]
    print("cells could make", round(e0["cells_potential"]), "| finishing can take", round(e0["finishing_capacity"]))
    for r in out["options"]:
        e = r.get("estimate")
        print("+".join(r["keys"]).ljust(9), (f"naive {e['naive']:6.0f}  capped {e['capped']:6.0f}" if e else " " * 27),
              f" DES {r['des']['parts']:6.1f} ±{r['des']['parts_ci']:.1f}  net/yr {r['economics']['net_per_year']:8.0f} ±{r['economics']['net_ci']:.0f} payback {r['economics']['payback_months']}",
              f" naive net {r['naive_economics']['net_per_year']:.0f}" if e else "")
    for s in out["sweep"]:
        print(s)
