"""Contact-tip maintenance prototype: when should a tip be changed before it fails?

1. Fit a Weibull life model to a training set that includes censored lives (tips changed while still working).
2. Pick the change interval with the lowest cost per arc-hour (age-replacement model, Barlow and Proschan).
3. Check the policy on a separate test set, against two simple rules: run to failure, and change at mean life.
4. Repeat with failures that do not depend on age. There, scheduled change must NOT help.
SIMULATED data. Tip life here is separate from the stop log used in the line model.
"""
import json, math, random
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "DATA"
COST = {"planned_usd": 6.0, "failure_usd": 34.0}   # assumption: planned change at a break vs unplanned stop plus rework


def draw(rng, beta, eta, n):
    return [eta * (-math.log(1 - rng.random())) ** (1 / beta) for _ in range(n)]


def fit(times, failed):
    """Weibull maximum likelihood with right-censoring. Bisection on beta."""
    logs = [math.log(t) for t in times]
    r = sum(failed)
    mlf = sum(l for l, f in zip(logs, failed) if f) / r
    def g(b):
        w = [t ** b for t in times]
        return sum(a * l for a, l in zip(w, logs)) / sum(w) - 1 / b - mlf
    lo, hi = 0.05, 30.0
    for _ in range(100):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if g(m) < 0 else (lo, m)
    b = (lo + hi) / 2
    return b, (sum(t ** b for t in times) / r) ** (1 / b)


def cost_rate(T, beta, eta, c=COST, steps=400):
    """Expected cost per hour when changing at age T or at failure, whichever comes first."""
    R = lambda t: math.exp(-((t / eta) ** beta))
    h = T / steps
    life = h * (0.5 + sum(R(i * h) for i in range(1, steps)) + R(T) / 2)
    return (c["planned_usd"] * R(T) + c["failure_usd"] * (1 - R(T))) / life


def best_interval(beta, eta):
    grid = [eta * i / 100 for i in range(5, 301)]
    return min(grid, key=lambda T: cost_rate(T, beta, eta))


def apply(lives, T, c=COST):
    used = sum(min(x, T) for x in lives)
    return sum(c["planned_usd"] if x > T else c["failure_usd"] for x in lives) / used


def study(beta, eta=9.0, seed=2027, ntrain=80, ntest=4000):
    rng = random.Random(f"{seed}|{beta}")
    life = draw(rng, beta, eta, ntrain)
    cens = [rng.uniform(4, 16) for _ in life]
    b, e = fit([min(x, y) for x, y in zip(life, cens)], [x <= y for x, y in zip(life, cens)])
    T = best_interval(b, e)
    test = draw(random.Random(f"test|{seed}|{beta}"), beta, eta, ntest)
    rtf, mean_life = apply(test, 1e9), e * math.gamma(1 + 1 / b)
    return {"true_beta": beta, "true_eta_h": eta, "fit_beta": b, "fit_eta_h": e, "interval_h": T,
            "test_cost_run_to_failure": rtf, "test_cost_policy": apply(test, T), "test_cost_change_at_mean_life": apply(test, mean_life),
            "saving_vs_run_to_failure": 1 - apply(test, T) / rtf}


if __name__ == "__main__":
    out = {"label": "SIMULATED", "cost_assumptions": COST, "wear_out": study(2.8), "random": study(1.0)}
    (DATA / "maintenance_results.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))
