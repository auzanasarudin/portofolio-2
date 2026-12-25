"""Attempts to break the P001 conclusion ('fix finishing before the largest cell stop')."""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean, stdev
sys.path.insert(0, str(Path(__file__).resolve().parent))
from simulate import load_config, DATA
from scenario import _pair, des, economics

SEEDS = range(20001, 20041)      # a third seed block, not used by scenario.py


def variant(cfg, f):
    c = json.loads(json.dumps(cfg))
    f(c)
    return c


if __name__ == "__main__":
    cfg, out = load_config(), []
    def scale(k):
        def f(c):
            for p in c["finishing"]["cycle_min"]: c["finishing"]["cycle_min"][p] *= k
        return f
    def cv(c):
        for s in c["stops"].values(): s["cv"] *= 2
    def buf(n): return lambda c: c["finishing"].update(buffer_capacity=n)
    def fragile(c): c["finishing"].update(mtbf_run_min=250)
    def solid(c): c["finishing"].update(mtbf_run_min=5000)
    cases = [("Base case, new random seeds", lambda c: None), ("Buffer 4 parts", buf(4)), ("Buffer 40 parts", buf(40)),
             ("Stop durations twice as variable", cv), ("Finishing breaks down twice as often", fragile),
             ("Finishing almost never breaks down", solid), ("Finishing 10% faster than assumed", scale(.9)), ("Finishing 20% faster than assumed", scale(.8))]
    with ProcessPoolExecutor() as pool:
        for name, f in cases:
            c = variant(cfg, f)
            a, b = des(c, ["O1"], SEEDS, pool), des(c, ["O4"], SEEDS, pool)
            ea, eb = (economics(c, [k], d["margin_usd"], d["margin_ci"]) for k, d in (("O1", a), ("O4", b)))
            out.append({"case": name, "o1_parts": a["parts"], "o1_ci": a["parts_ci"], "o4_parts": b["parts"], "o4_ci": b["parts_ci"],
                        "o1_net": ea["net_per_year"], "o4_net": eb["net_per_year"], "o4_better": eb["net_per_year"] > ea["net_per_year"]})
        single = list(pool.map(_pair, [(cfg, ["O1"], s) for s in range(30001, 30201)]))
        base = [x[2] for x in single]
    r = {"cases": out,
         "o4_break_even_extra_recurring": out[0]["o4_net"] - out[0]["o1_net"],
         "month_to_month_sd_parts": stdev(base), "o1_true_gain": mean(x[0] for x in single),
         "o1_share_of_months_with_no_gain": mean(x[0] <= 0 for x in single)}
    (DATA / "inversion_results.json").write_text(json.dumps(r, indent=1), encoding="utf-8")
    for x in out: print({k: round(v, 1) if isinstance(v, float) else v for k, v in x.items()})
    print({k: v for k, v in r.items() if k != "cases"})
