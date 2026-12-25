"""Measure / Analyse / Control tools used in the DMAIC part of P001. Standard library only."""
import math
from statistics import NormalDist, mean, stdev

D2 = {2: 1.128, 3: 1.693, 4: 2.059, 5: 2.326}
A2 = {2: 1.880, 3: 1.023, 4: 0.729, 5: 0.577}
D3D4 = {2: (0, 3.267), 3: (0, 2.574), 4: (0, 2.282), 5: (0, 2.114)}


def i_mr(x):
    mr = mean(abs(a - b) for a, b in zip(x, x[1:]))
    m = mean(x)
    return {"center": m, "mr_bar": mr, "ucl": m + 3 * mr / D2[2], "lcl": m - 3 * mr / D2[2]}


def p_chart(defectives, sizes, baseline=None):
    """Limits from the first `baseline` points (phase I); every point is then judged against them."""
    b = baseline or len(sizes)
    pbar = sum(defectives[:b]) / sum(sizes[:b])
    pts = []
    for d, n in zip(defectives, sizes):
        s = math.sqrt(pbar * (1 - pbar) / n) if n else 0
        u, l = pbar + 3 * s, max(0, pbar - 3 * s)
        p = d / n if n else None
        pts.append({"p": p, "ucl": u, "lcl": l, "signal": p is not None and (p > u or p < l)})
    return {"pbar": pbar, "points": pts}


def xbar_r(groups, baseline=None):
    n, b = len(groups[0]), baseline or len(groups)
    xs, rs = [mean(g) for g in groups], [max(g) - min(g) for g in groups]
    xb, rb = mean(xs[:b]), mean(rs[:b])
    u, l = xb + A2[n] * rb, xb - A2[n] * rb
    return {"xbar": xb, "rbar": rb, "sigma_within": rb / D2[n], "ucl_x": u, "lcl_x": l, "ucl_r": D3D4[n][1] * rb,
            "means": xs, "ranges": rs, "signals": [i for i, v in enumerate(xs) if v > u or v < l]}


def capability(groups, lsl, usl):
    """Cp/Cpk use within-subgroup sigma, Pp/Ppk overall sigma. Only meaningful on a stable process."""
    c = xbar_r(groups)
    flat = [v for g in groups for v in g]
    m, sw, so = mean(flat), c["sigma_within"], stdev(flat)
    f = lambda s: ((usl - lsl) / (6 * s), min(usl - m, m - lsl) / (3 * s))
    (cp, cpk), (pp, ppk) = f(sw), f(so)
    return {"mean": m, "sigma_within": sw, "sigma_overall": so, "cp": cp, "cpk": cpk, "pp": pp, "ppk": ppk}


def dpmo(defects, units, opportunities=1):
    d = defects / (units * opportunities)
    z = NormalDist().inv_cdf(1 - d) if 0 < d < 1 else None
    return {"dpmo": d * 1e6, "z_long_term": z, "sigma_level_with_1_5_shift": None if z is None else z + 1.5}
