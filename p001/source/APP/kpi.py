"""KPI engine. Input: rows from the CSV tables. All times in minutes.

Weighted aggregation: sum the numerators and denominators first, then divide.
Averaging shift-level OEE percentages is wrong when shifts differ in run time or mix.
"""
import csv, sqlite3
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "DATA"
INT = {"continued", "day", "shift", "stop_id", "total_count", "first_pass_good", "rework", "scrap", "finished_A", "finished_B"}
TEXT = {"date", "cell", "category"}


def read(name, folder=DATA):
    with open(Path(folder) / f"{name}.csv", encoding="utf-8") as f:
        return [{k: v if k in TEXT else int(v) if k in INT else float(v) for k, v in r.items()} for r in csv.DictReader(f)]


def div(a, b):
    """None (not zero) when the ratio is undefined, so a missing value never looks like a bad one."""
    return a / b if b else None


def validate(shifts, stops):
    """Return a list of data problems. An empty list means the tables passed."""
    e = []
    if not shifts:
        return ["shift_log is empty"]
    by = {}
    for s in stops:
        if s["duration_min"] < 0:
            e.append(f"stop {s['stop_id']}: negative duration")
        k = (s["day"], s["shift"], s["cell"])
        by[k] = by.get(k, 0) + s["duration_min"]
    for r in shifts:
        k = (r["day"], r["shift"], r["cell"])
        w = f"day {k[0]} shift {k[1]} cell {k[2]}"
        if min(r["planned_production_min"], r["run_min"], r["downtime_min"], r["arc_on_min"], r["total_count"]) < 0:
            e.append(f"{w}: negative value")
        if abs(r["run_min"] + r["downtime_min"] - r["planned_production_min"]) > 0.05:
            e.append(f"{w}: run + downtime does not equal planned production time")
        if abs(by.get(k, 0) - r["downtime_min"]) > 0.05:
            e.append(f"{w}: stop log does not add up to downtime")
        if r["first_pass_good"] + r["rework"] + r["scrap"] != r["total_count"]:
            e.append(f"{w}: good + rework + scrap does not equal total")
        if r["arc_on_min"] > r["run_min"] + 0.05:
            e.append(f"{w}: arc-on time exceeds run time")
    return e


def kpis(shifts, stops, cost):
    s = lambda k: sum(r[k] for r in shifts)
    ppt, run, total = s("planned_production_min"), s("run_min"), s("total_count")
    good, rework, scrap = s("first_pass_good"), s("rework"), s("scrap")
    ideal = sum(r["ideal_cycle_min"] * r["total_count"] for r in shifts)
    blocked = sum(x["duration_min"] for x in stops if x["category"].startswith("Blocked"))
    accepted = good + rework
    A, P, Q = div(run, ppt), div(ideal, run), div(good, total)
    oee = None if None in (A, P, Q) else A * P * Q
    tips = sum(x["category"] == "Wire feed / contact tip" and not x["continued"] for x in stops)
    alarms = sum(x["category"] == "Robot alarm / collision" and not x["continued"] for x in stops)
    c = {"Labour": ppt / 60 * cost["labour_per_h"], "Machine": ppt / 60 * cost["machine_per_h"],
         "Consumables": s("wire_kg") * cost["wire_per_kg"] + s("gas_m3") * cost["gas_per_m3"] + tips * cost["tip_per_event"],
         "Energy": s("energy_kwh") * cost["energy_per_kwh"], "Repair": alarms * cost["repair_per_alarm_event"],
         "Rework and scrap": rework * cost["rework_per_part"] + scrap * cost["scrap_per_part"]}
    tot = sum(c.values())
    warn = []
    if P is not None and P > 1:
        warn.append("Performance above 100%: check the ideal cycle time or the counts.")
    return {"planned_h": ppt / 60, "run_h": run / 60, "availability": A, "performance": P, "quality": Q, "oee": oee,
            "oee_excl_blocking": None if oee is None or ppt == blocked else run / (ppt - blocked) * P * Q,
            "arc_on_ratio": div(s("arc_on_min"), run), "arc_on_of_planned": div(s("arc_on_min"), ppt),
            "total": total, "first_pass_good": good, "rework": rework, "scrap": scrap, "accepted": accepted,
            "good_per_planned_h": div(good, ppt / 60), "blocked_h": blocked / 60,
            "cost_total": tot, "cost_breakdown": c, "cost_per_accepted": div(tot, accepted), "cost_per_first_pass_good": div(tot, good),
            "kwh_per_accepted": div(s("energy_kwh"), accepted), "warnings": warn}


def pareto(stops):
    d = {}
    for x in stops:
        m, n = d.get(x["category"], (0, 0))
        d[x["category"]] = (m + x["duration_min"], n + (not x["continued"]))
    tot, cum, out = sum(v[0] for v in d.values()), 0, []
    for k, (m, n) in sorted(d.items(), key=lambda i: -i[1][0]):
        cum += m
        out.append({"category": k, "hours": m / 60, "events": n, "share": m / tot, "cumulative": cum / tot})
    return out


VIEW = """
CREATE VIEW cell_kpi AS
SELECT cell,
  SUM(run_min)/SUM(planned_production_min)                         AS availability,
  SUM(ideal_cycle_min*total_count)/SUM(run_min)                    AS performance,
  1.0*SUM(first_pass_good)/SUM(total_count)                        AS quality,
  SUM(ideal_cycle_min*total_count)/SUM(planned_production_min)
    *SUM(first_pass_good)/SUM(total_count)                         AS oee,
  SUM(arc_on_min)/SUM(run_min)                                     AS arc_on_ratio
FROM shift_log GROUP BY cell;
CREATE VIEW downtime_pareto AS
SELECT category, SUM(1-continued) AS events, SUM(duration_min)/60 AS hours,
  SUM(duration_min)/SUM(SUM(duration_min)) OVER () AS share
FROM stop_log GROUP BY category ORDER BY hours DESC;
"""


def build_db(path, folder=DATA):
    path = Path(path)
    path.unlink(missing_ok=True)
    db = sqlite3.connect(path)
    for t in ("shift_log", "stop_log", "finishing_log", "leg_size"):
        rows = read(t, folder)
        cols = ", ".join(f"{k} {'TEXT' if k in TEXT else 'INTEGER' if k in INT else 'REAL'}" for k in rows[0])
        db.execute(f"CREATE TABLE {t} ({cols})")
        db.executemany(f"INSERT INTO {t} VALUES ({','.join('?' * len(rows[0]))})", [tuple(r.values()) for r in rows])
    db.executescript(VIEW)
    db.commit()
    return db
