"""Condition-based (predictive) maintenance prototype for a robot wire feeder. SIMULATED signal.

Each unit wears at its own speed. A wear index (100 = failure) is read every 4 arc hours with noise.
Four policies are tuned on 40 training units and then judged on 400 other units:
  run to failure | change at a fixed age | change when the reading passes a limit | change when a trend predicts failure soon
Second case: many failures come suddenly, without warning in the signal. There, monitoring should help far less.
"""
import json, random
from pathlib import Path
from statistics import mean
DATA = Path(__file__).resolve().parent.parent / "DATA"
STEP, LIMIT, WINDOW = 4.0, 100.0, 6
COST = {"planned_usd": 45.0, "failure_usd": 320.0, "monitoring_usd_per_h": 0.05}


def units(n, seed, sudden=False):
    rng, out = random.Random(f"{seed}|{sudden}"), []
    for _ in range(n):
        x0, k, life = rng.uniform(5, 15), rng.lognormvariate(0, 0.35), None
        true = lambda t: x0 + 0.27 * k * t ** 1.2
        life = ((LIMIT - x0) / (0.27 * k)) ** (1 / 1.2)
        if sudden:
            life = min(life, rng.expovariate(1 / 90))
        r, t = [], STEP
        while t < life:
            r.append(round(true(t) + rng.gauss(0, 3), 2)); t += STEP
        out.append({"life": life, "readings": r})
    return out


def rul(readings):
    """Straight line through the last WINDOW readings. None while there are too few readings or no upward trend."""
    y = readings[-WINDOW:]
    if len(y) < WINDOW:
        return None
    x = [i * STEP for i in range(WINDOW)]
    mx, my = mean(x), mean(y)
    b = sum((a - mx) * (c - my) for a, c in zip(x, y)) / sum((a - mx) ** 2 for a in x)
    return None if b <= 0 else max(0.0, (LIMIT - my) / b - (x[-1] - mx))


def run(us, policy, p=0.0):
    """Cost per arc hour, and share of units that failed in service."""
    cost = hours = fails = 0
    for u in us:
        stop = u["life"]
        if policy == "age":
            stop = min(stop, p)
        elif policy in ("limit", "trend"):
            for i in range(1, len(u["readings"]) + 1):
                r = rul(u["readings"][:i]) if policy == "trend" else None
                if (policy == "limit" and u["readings"][i - 1] >= p) or (r is not None and r <= p):
                    stop = i * STEP; break
        failed = stop >= u["life"]
        fails += failed
        cost += COST["failure_usd"] if failed else COST["planned_usd"]
        cost += COST["monitoring_usd_per_h"] * stop if policy in ("limit", "trend") else 0
        hours += stop
    return cost / hours, fails / len(us)


GRID = {"none": [0], "age": range(8, 301, 4), "limit": range(40, 100, 3), "trend": range(2, 61, 2)}


def rul_error(us, train, share):
    """Mean absolute error in hours at a given share of life: trend against 'average life minus age'."""
    ml, a, b = mean(u["life"] for u in train), [], []
    for u in us:
        n = int(u["life"] * share / STEP)
        p = rul(u["readings"][:n]) if n else None
        if p is None: continue
        true = u["life"] - n * STEP
        a.append(abs(p - true)); b.append(abs(max(0, ml - n * STEP) - true))
    return {"share_of_life": share, "units": len(a), "trend_mae_h": mean(a), "average_life_mae_h": mean(b)}


def study(sudden):
    tr, te = units(40, 2027, sudden), units(400, 7301, sudden)
    out = []
    for name, grid in GRID.items():
        p = min(grid, key=lambda v: run(tr, name, v)[0])
        c, f = run(te, name, p)
        out.append({"policy": name, "setting": p, "test_cost_per_h": c, "failed_share": f})
    return {"policies": out, "rul_error": [rul_error(te, tr, s) for s in (0.5, 0.75, 0.9)]}


if __name__ == "__main__":
    out = {"label": "SIMULATED", "cost_assumptions": COST, "step_h": STEP, "limit": LIMIT, "window": WINDOW,
           "gradual": study(False), "sudden": study(True), "examples": units(8, 55)}
    (DATA / "predictive_results.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for k in ("gradual", "sudden"):
        print(k); [print("  ", p) for p in out[k]["policies"] + out[k]["rul_error"]]
