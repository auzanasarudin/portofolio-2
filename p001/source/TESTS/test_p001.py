import csv, json, math, shutil, subprocess, sys
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "APP"))
import kpi, scenario, simulate, sixsigma as q

CFG = simulate.load_config()
COST = CFG["cost_usd"]


@pytest.fixture(scope="module")
def data():
    return kpi.read("shift_log"), kpi.read("stop_log"), kpi.read("finishing_log")


def row(**k):
    b = dict(day=1, date="2027-01-04", shift=1, cell="A", planned_production_min=450.0, run_min=360.0, downtime_min=90.0,
             ideal_cycle_min=10.0, total_count=30, first_pass_good=27, rework=2, scrap=1, arc_on_min=180.0,
             energy_kwh=30.0, wire_kg=13.5, gas_m3=3.24)
    b.update(k)
    return b


def stop(cat="Fit-up / fixture", d=90.0, **k):
    return dict(dict(stop_id=1, day=1, date="2027-01-04", shift=1, cell="A", category=cat, start_min=0.0, duration_min=d, continued=0), **k)


# ---- hand calculation (worked on paper in VALIDATION.md section 2)
def test_hand_calculation():
    k = kpi.kpis([row()], [stop()], COST)
    assert k["availability"] == pytest.approx(0.8)
    assert k["performance"] == pytest.approx(0.833333, abs=1e-6)
    assert k["quality"] == pytest.approx(0.9)
    assert k["oee"] == pytest.approx(0.6)
    assert k["arc_on_ratio"] == pytest.approx(0.5)
    assert k["good_per_planned_h"] == pytest.approx(3.6)
    assert k["cost_total"] == pytest.approx(274.41)
    assert k["cost_per_accepted"] == pytest.approx(9.46241, abs=1e-5)


def test_oee_identity(data):
    """OEE must also equal ideal time of good parts / planned time, when one part type is made."""
    for c in "AB":
        s = [r for r in data[0] if r["cell"] == c]
        k = kpi.kpis(s, [x for x in data[1] if x["cell"] == c], COST)
        direct = sum(r["ideal_cycle_min"] * r["first_pass_good"] for r in s) / sum(r["planned_production_min"] for r in s)
        assert k["oee"] == pytest.approx(direct, rel=1e-9)


# ---- edge cases
def test_no_production():
    k = kpi.kpis([row(run_min=0.0, downtime_min=450.0, total_count=0, first_pass_good=0, rework=0, scrap=0, arc_on_min=0.0)], [stop(d=450.0)], COST)
    assert k["availability"] == 0 and k["performance"] is None and k["oee"] is None and k["cost_per_accepted"] is None

def test_empty():
    assert kpi.kpis([], [], COST)["oee"] is None and kpi.validate([], []) and kpi.pareto([]) == []

def test_all_scrap():
    k = kpi.kpis([row(first_pass_good=0, rework=0, scrap=30)], [stop()], COST)
    assert k["quality"] == 0 and k["oee"] == 0 and k["cost_per_accepted"] is None

def test_performance_over_100_is_flagged():
    assert kpi.kpis([row(total_count=40, first_pass_good=40, rework=0, scrap=0)], [stop()], COST)["warnings"]

@pytest.mark.parametrize("bad", [dict(run_min=-5.0), dict(run_min=400.0), dict(first_pass_good=30), dict(arc_on_min=400.0)])
def test_validator_catches(bad):
    assert kpi.validate([row(**bad)], [stop()])

def test_validator_catches_missing_stop():
    assert kpi.validate([row()], [stop(d=60.0)]) and not kpi.validate([row()], [stop()])


# ---- dataset integrity
def test_dataset_valid(data):
    assert kpi.validate(data[0], data[1]) == [] and len(data[0]) == 120

def test_no_overlapping_stops(data):
    by = {}
    for s in data[1]:
        by.setdefault((s["day"], s["shift"], s["cell"]), []).append((s["start_min"], s["start_min"] + s["duration_min"]))
    for v in by.values():
        v.sort()
        assert all(b[0] >= a[1] - 0.002 for a, b in zip(v, v[1:])) and v[-1][1] <= 450.002

def test_dataset_reproducible(data):
    t = simulate.to_tables(simulate.simulate(CFG, CFG["seed"]))
    assert [r["run_min"] for r in t["shift_log"]] == [r["run_min"] for r in data[0]]
    assert len(t["stop_log"]) == len(data[1])

def test_sql_matches_python(data, tmp_path):
    db = kpi.build_db(tmp_path / "t.db")
    for cell, a, p, qual, oee, arc in db.execute("SELECT * FROM cell_kpi"):
        k = kpi.kpis([r for r in data[0] if r["cell"] == cell], [], COST)
        assert (a, p, qual, oee, arc) == pytest.approx((k["availability"], k["performance"], k["quality"], k["oee"], k["arc_on_ratio"]))
    sql = [r[:3] for r in db.execute("SELECT category, events, hours FROM downtime_pareto")]
    assert [(p["category"], p["events"]) for p in kpi.pareto(data[1])] == [r[:2] for r in sql]


# ---- simulator verification against results known in advance
def quiet(**f):
    c = json.loads(json.dumps(CFG))
    for s in c["stops"].values(): s["mtbf_run_min"] = 1e12
    for x in c["cells"].values(): x.update(speed_loss_mean=1e-9, microstop_per_cycle=0, p_scrap=0, p_rework=0)
    c["assignable_cause"]["from_day"] = 99
    c["finishing"].update(mtbf_run_min=1e12, cycle_cv=0, initial_buffer=0, **f)
    return c

def test_deterministic_unconstrained():
    s = simulate.simulate(quiet(cycle_min={"A": 0.1, "B": 0.1}), 1)
    n = {c: sum(p[1] == c for p in s.parts) for c in "AB"}
    assert abs(n["A"] - 2700) <= 1 and abs(n["B"] - 27000 / 14) <= 1

def test_deterministic_finishing_bound():
    s = simulate.simulate(quiet(cycle_min={"A": 20.0, "B": 20.0}), 1)
    assert abs(len(s.fin) - 1350) <= 2 and s.max_buf <= CFG["finishing"]["buffer_capacity"]

def test_availability_matches_theory():
    """With finishing out of the way, availability = 1 / (1 + sum(MDT/MTBF))."""
    c = json.loads(json.dumps(CFG)); c["finishing"]["cycle_min"] = {"A": 0.1, "B": 0.1}
    theory = 1 / (1 + sum(s["mean_min"] / s["mtbf_run_min"] for s in c["stops"].values()))
    a = [simulate.summary(simulate.simulate(c, s))["A"]["RUN"] / 27000 for s in range(60)]
    assert sum(a) / 60 == pytest.approx(theory, abs=0.006)

def test_conservation():
    s = simulate.simulate(CFG, 5)
    fwd = sum(p[2] != "scrap" for p in s.parts)
    held = CFG["finishing"]["initial_buffer"] + fwd - len(s.fin)
    assert 0 <= held <= CFG["finishing"]["buffer_capacity"] + 3      # buffer + 1 in finishing + 2 blocked cells

def test_zero_change_gives_zero_effect():
    c = json.loads(json.dumps(CFG)); c["options"]["O1"]["reduction"] = 0.0
    assert scenario._pair((c, ["O1"], 9001))[:2] == (0, 0)

def test_naive_agrees_with_simulation_when_finishing_is_fast(data):
    """The simple estimate is right in the one case where it should be: no downstream limit."""
    c = json.loads(json.dumps(CFG)); c["finishing"]["cycle_min"] = {"A": 1.0, "B": 1.0}
    d = [scenario._pair((c, ["O1"], s))[0] for s in range(9001, 9041)]
    naive = scenario.estimate(*data, CFG["options"]["O1"], CFG)["naive"]
    assert sum(d) / 40 == pytest.approx(naive, rel=0.15)


# ---- Six Sigma tools
def test_imr_nist_example():
    """NIST/SEMATECH e-Handbook 6.3.2.2: mean 50.81, MR-bar 1.8778, limits 55.8041 and 45.8159."""
    r = q.i_mr([49.6, 47.6, 49.9, 51.3, 47.8, 51.2, 52.6, 52.4, 53.6, 52.1])
    assert (r["center"], r["mr_bar"], r["ucl"], r["lcl"]) == pytest.approx((50.81, 1.8778, 55.8041, 45.8159), abs=1e-4)

def test_dpmo_known_values():
    assert q.dpmo(34, 10_000_000)["sigma_level_with_1_5_shift"] == pytest.approx(6.0, abs=0.01)
    assert q.dpmo(66807, 1_000_000)["sigma_level_with_1_5_shift"] == pytest.approx(3.0, abs=0.001)

def test_capability_formula():
    c = q.capability([[9, 10, 11, 10, 10]] * 4, 4, 16)
    s = 2 / 2.326
    assert c["cp"] == pytest.approx(12 / (6 * s)) and c["cpk"] == pytest.approx(c["cp"])

def daily(shifts, cell):
    d = [[r for r in shifts if r["cell"] == cell and r["day"] == i] for i in range(1, 31)]
    return [sum(r["rework"] + r["scrap"] for r in x) for x in d], [sum(r["total_count"] for r in x) for x in d]

def test_p_chart_finds_planted_cause_only(data):
    b = q.p_chart(*daily(data[0], "B"), baseline=15)
    hits = {i + 1 for i, p in enumerate(b["points"]) if p["signal"]}
    assert hits and hits <= set(range(19, 24))
    assert not any(p["signal"] for p in q.p_chart(*daily(data[0], "A"), baseline=15)["points"])


# ---- the browser engine must give the same numbers as this one
@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_browser_engine_matches(data):
    js = ("const E=require('./web/engine.js'),fs=require('fs');const r=n=>E.parseCSV(fs.readFileSync('../DATA/'+n+'.csv','utf8'));"
          "const c=JSON.parse(fs.readFileSync('config.json'));const s=r('shift_log'),t=r('stop_log'),f=r('finishing_log');"
          "const o={v:E.validate(s,t),k:{}};for(const x of ['A','B'])o.k[x]=E.kpis(s.filter(r=>r.cell==x),t.filter(r=>r.cell==x),c.cost_usd);"
          "o.all=E.kpis(s,t,c.cost_usd);o.p=E.pareto(t);o.w=E.tipCostRate(5,2.8,9,6,34);o.e=E.estimate(s,t,{target:'Waiting for parts / crane',reduction:.5},E.finishingCapacity(f));console.log(JSON.stringify(o))")
    o = json.loads(subprocess.run(["node", "-e", js], cwd=ROOT / "APP", capture_output=True, text=True, check=True).stdout)
    assert o["v"] == []
    for c, got in list(o["k"].items()) + [(None, o["all"])]:
        want = kpi.kpis([r for r in data[0] if c in (None, r["cell"])], [r for r in data[1] if c in (None, r["cell"])], COST)
        for key in ("availability", "performance", "quality", "oee", "oee_excl_blocking", "arc_on_ratio", "accepted", "good_per_planned_h", "cost_total", "cost_per_accepted", "kwh_per_accepted"):
            assert got[key] == pytest.approx(want[key]), key
    assert [(p["category"], p["events"]) for p in o["p"]] == [(p["category"], p["events"]) for p in kpi.pareto(data[1])]
    assert o["w"] == pytest.approx(__import__('maintenance').cost_rate(5, 2.8, 9))
    e = scenario.estimate(*data, CFG["options"]["O1"], CFG)
    assert (o["e"]["naive"], o["e"]["capped"]) == pytest.approx((e["naive"], e["capped"]))


# ---- maintenance prototype
import maintenance as mt

def test_weibull_fit_recovers_known_parameters():
    import random
    b, e = mt.fit(mt.draw(random.Random(3), 2.8, 9.0, 20000), [True] * 20000)
    assert (b, e) == pytest.approx((2.8, 9.0), rel=0.03)

def test_run_to_failure_cost_is_failure_cost_over_mean_life():
    assert mt.cost_rate(90, 2.8, 9.0) == pytest.approx(34 / (9 * math.gamma(1 + 1 / 2.8)), rel=0.005)

def test_scheduled_change_never_helps_random_failures():
    rates = [mt.cost_rate(T, 1.0, 9.0) for T in (2, 5, 9, 18, 60)]
    assert rates == sorted(rates, reverse=True)      # later is always cheaper: do not schedule

def test_scheduled_change_helps_wear_out():
    assert mt.study(2.8)["saving_vs_run_to_failure"] > 0.2


# ---- welding cost and robot lifecycle calculators
import weldcost as wc

def test_joint_cost_by_hand():
    # leg 6, length 1000, no excess: 18,000 mm3 x 7.85e-3 = 141.3 g. At 6 kg/h = 1.413 min arc, 50% arc-on = 2.826 min
    r = wc.joint(dict(wc.JOINT, length_mm=1000.0, excess=0.0, deposition_kg_h=6.0, arc_on=0.5, labour_machine_per_h=30.0, wire_yield=1.0, wire_per_kg=2.0, gas_l_min=20.0, gas_per_m3=5.0, arc_kw=10.0, idle_kw=0.0, energy_per_kwh=0.1))
    assert (r["weld_g"], r["arc_min"], r["total_min"]) == pytest.approx((141.3, 1.413, 2.826))
    assert r["total"] == pytest.approx(1.413 + 0.2826 + 0.1413 + 0.02355)      # labour, wire, gas, energy

def test_joint_cost_grows_with_the_square_of_the_leg():
    f = lambda leg: wc.joint(dict(wc.JOINT, leg_mm=leg))["total"]
    assert f(12) == pytest.approx(4 * f(6))

def test_lifecycle_one_year_and_no_discount_by_hand():
    c = dict(wc.CELL, price=1000.0, install=100.0, operating=50.0, maintenance=10.0, growth=1.0, value_loss=0.5, rate=0.0, years=2)
    assert wc.lifecycle(c)["eac"] == pytest.approx([1100 + 60 - 500, (1100 + 60 + 70 - 250) / 2])

def test_no_maintenance_growth_means_keep_it():
    assert wc.lifecycle(dict(wc.CELL, growth=0.0))["economic_life"] == wc.CELL["years"]


# ---- predictive maintenance prototype
import predictive as pr

def test_rul_exact_on_a_clean_line():
    y = [10 + 2 * i for i in range(10)]              # +2 per 4 h, last reading 28, so (100-28)/0.5 = 144 h left
    assert pr.rul(y) == pytest.approx(144)

def test_rul_refuses_without_evidence():
    assert pr.rul([10] * 5) is None and pr.rul([50, 49, 48, 47, 46, 45]) is None

def test_prediction_beats_schedule_only_when_wear_warns():
    r = json.loads((ROOT / "DATA/predictive_results.json").read_text())
    c = lambda k: {p["policy"]: p["test_cost_per_h"] for p in r[k]["policies"]}
    g, s = c("gradual"), c("sudden")
    assert 1 - g["trend"] / g["age"] > 0.3 and 1 - s["trend"] / s["age"] < 0.1
    assert all(e["trend_mae_h"] < e["average_life_mae_h"] for e in r["gradual"]["rul_error"])

def test_training_and_test_units_differ():
    a, b = pr.units(40, 2027), pr.units(400, 7301)
    assert not {u["life"] for u in a} & {u["life"] for u in b}

@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_calculators_match_in_browser_engine():
    u = pr.units(8, 55)
    js = f"const E=require('./web/engine.js');console.log(JSON.stringify([E.joint({json.dumps(wc.JOINT)}),E.lifecycle({json.dumps(wc.CELL)}),{json.dumps([x['readings'][:9] for x in u])}.map(y=>E.rul(y,4,100,6))]))"
    a, b, c = json.loads(subprocess.run(["node", "-e", js], cwd=ROOT / "APP", capture_output=True, text=True, check=True).stdout)
    p, q2 = wc.joint(wc.JOINT), wc.lifecycle(wc.CELL)
    assert a["total"] == pytest.approx(p["total"]) and a["kwh"] == pytest.approx(p["kwh"])
    assert b["eac"] == pytest.approx(q2["eac"]) and b["economic_life"] == q2["economic_life"]
    assert c == pytest.approx([pr.rul(x["readings"][:9]) for x in u])
