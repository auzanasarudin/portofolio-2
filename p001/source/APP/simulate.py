"""Discrete-event model: two robotic welding cells -> finite buffer -> one finishing station.

Standard library only. Time unit is minutes of planned production time (breaks removed).
Each random source has its own stream, so scenarios can be compared with common random numbers.
Everything produced here is SIMULATED.
"""
import copy, csv, datetime as dt, heapq, json, math, random
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "DATA"
BLOCKED = "Blocked by finishing"


def load_config():
    return json.loads((HERE / "config.json").read_text(encoding="utf-8"))


def lognorm(rng, mean, cv):
    if cv <= 0:
        return mean
    s2 = math.log(1 + cv * cv)
    return rng.lognormvariate(math.log(mean) - s2 / 2, math.sqrt(s2))


def apply_options(cfg, keys):
    """Return a changed copy of cfg. Downtime options cut stop frequency in both cells."""
    c = copy.deepcopy(cfg)
    for k in keys:
        o = c["options"][k]
        if o["target"] == "FINISHING":
            for p in c["finishing"]["cycle_min"]:
                c["finishing"]["cycle_min"][p] *= 1 - o["reduction"]
        else:
            c["stops"][o["target"]]["mtbf_run_min"] /= 1 - o["reduction"]
    return c


class Line:
    def __init__(self, cfg, seed):
        self.c, self.now, self.q, self.n = cfg, 0.0, [], 0
        h = cfg["horizon"]
        self.shift_len = h["shift_min"] - h["planned_break_min"]
        self.end = h["days"] * h["shifts"] * self.shift_len
        self.seed = seed
        self.buf = ["A", "B"] * (cfg["finishing"]["initial_buffer"] // 2)
        self.wait_put, self.wait_get = [], []
        self.seg = []      # (unit, state, category, t0, t1)
        self.parts = []    # (t, cell, result)
        self.fin = []      # (t, cell)
        self.max_buf = len(self.buf)

    def rng(self, *name):
        return random.Random(f"{self.seed}|{'|'.join(name)}")

    def at(self, t, gen):
        self.n += 1
        heapq.heappush(self.q, (t, self.n, gen))

    def run(self):
        for cell in self.c["cells"]:
            self.at(0.0, self.cell(cell))
        self.at(0.0, self.finishing())
        while self.q and self.q[0][0] < self.end:
            self.now, _, g = heapq.heappop(self.q)
            d = next(g)
            if d is not None:           # None means parked on the buffer
                self.at(self.now + d, g)
        for unit, state, cat, t0, _ in list(self.wait_put) + list(self.wait_get):
            self.seg.append((unit, state, cat, t0, self.end))
        self.seg = [(u, s, k, a, min(b, self.end)) for u, s, k, a, b in self.seg if a < self.end and b > a]
        return self

    def wake(self, lst):
        if lst:
            u, s, k, t0, g = lst.pop(0)
            self.seg.append((u, s, k, t0, self.now))
            self.at(self.now, g)

    def log(self, unit, state, cat, dur):
        self.seg.append((unit, state, cat, self.now, self.now + dur))
        return dur

    def cell(self, name):
        p = self.c["cells"][name]
        me = None
        clocks = {}
        for k, s in self.c["stops"].items():
            ra, rd = self.rng(name, k, "arrive"), self.rng(name, k, "dur")
            clocks[k] = [ra.expovariate(1.0) * s["mtbf_run_min"], ra, rd, s]
        rs, rm, rq = self.rng(name, "speed"), self.rng(name, "micro"), self.rng(name, "quality")
        cause = self.c["assignable_cause"]
        day_len = self.shift_len * self.c["horizon"]["shifts"]
        while True:
            run = p["ideal_cycle_min"] * (1 + rs.expovariate(1 / p["speed_loss_mean"]))
            if rm.random() < p["microstop_per_cycle"]:
                run += rm.expovariate(1 / p["microstop_mean_min"])
            while run > 1e-9:
                k = min(clocks, key=lambda x: clocks[x][0])
                step = min(run, clocks[k][0])
                yield self.log(name, "RUN", "", step)
                run -= step
                for v in clocks.values():
                    v[0] -= step
                if clocks[k][0] <= 1e-9:
                    _, ra, rd, s = clocks[k]
                    yield self.log(name, "STOP", k, lognorm(rd, s["mean_min"], s["cv"]))
                    clocks[k][0] = ra.expovariate(1.0) * s["mtbf_run_min"]
            day = int(self.now // day_len) + 1
            pr = p["p_rework"]
            if cause["cell"] == name and cause["from_day"] <= day <= cause["to_day"]:
                pr = cause["p_rework"]
            u = rq.random()
            res = "scrap" if u < p["p_scrap"] else "rework" if u < p["p_scrap"] + pr else "good"
            self.parts.append((self.now, name, res))
            if res == "scrap":
                continue
            while len(self.buf) >= self.c["finishing"]["buffer_capacity"]:
                self.wait_put.append((name, "STOP", BLOCKED, self.now, self._self(name)))
                yield None
            self.buf.append(name)
            self.max_buf = max(self.max_buf, len(self.buf))
            self.wake(self.wait_get)

    def _self(self, name):
        return self.gens[name]

    def finishing(self):
        f = self.c["finishing"]
        rc, ra, rd = self.rng("FIN", "cycle"), self.rng("FIN", "arrive"), self.rng("FIN", "dur")
        clock = ra.expovariate(1.0) * f["mtbf_run_min"]
        while True:
            while not self.buf:
                self.wait_get.append(("FIN", "STARVED", "Starved", self.now, self._self("FIN")))
                yield None
            part = self.buf.pop(0)
            self.wake(self.wait_put)
            run = max(0.1, rc.gauss(1.0, f["cycle_cv"])) * f["cycle_min"][part]
            while run > 1e-9:
                step = min(run, clock)
                yield self.log("FIN", "RUN", "", step)
                run -= step
                clock -= step
                if clock <= 1e-9:
                    yield self.log("FIN", "STOP", "Finishing breakdown", lognorm(rd, f["mean_down_min"], f["down_cv"]))
                    clock = ra.expovariate(1.0) * f["mtbf_run_min"]
            self.fin.append((self.now, part))


def simulate(cfg, seed):
    line = Line(cfg, seed)
    line.gens = {}
    # keep a handle on each generator so a parked process can be resumed
    orig_cell, orig_fin = line.cell, line.finishing
    line.cell = lambda n: line.gens.setdefault(n, orig_cell(n))
    line.finishing = lambda: line.gens.setdefault("FIN", orig_fin())
    return line.run()


def summary(line):
    out = {"finished": len(line.fin), "finished_A": 0, "finished_B": 0, "max_buffer": line.max_buf}
    for _, c in line.fin:
        out["finished_" + c] += 1
    for u in ("A", "B", "FIN"):
        out[u] = {}
        for unit, state, cat, a, b in line.seg:
            if unit == u:
                key = cat or state
                out[u][key] = out[u].get(key, 0.0) + b - a
    return out


def to_tables(line):
    """Split segments at shift boundaries and build the CSV-ready tables."""
    cfg, L = line.c, line.shift_len
    h, u = cfg["horizon"], cfg["utilities"]
    start = dt.date.fromisoformat(h["start_date"])
    dates, d = [], start
    while len(dates) < h["days"]:
        if d.weekday() < 6:                  # Monday to Saturday working pattern
            dates.append(d.isoformat())
        d += dt.timedelta(days=1)
    slot = lambda i: (i // h["shifts"] + 1, dates[i // h["shifts"]], i % h["shifts"] + 1)
    nslots = h["days"] * h["shifts"]
    run = {(x, i): 0.0 for x in ("A", "B", "FIN") for i in range(nslots)}
    down = dict(run)
    starved = {i: 0.0 for i in range(nslots)}
    stops = []
    for unit, state, cat, a, b in sorted(line.seg, key=lambda s: (s[3], s[0])):
        i, cont = int(a // L), 0
        while a < b - 1e-9 and i < nslots:
            e = min(b, (i + 1) * L)
            if state == "RUN":
                run[unit, i] += e - a
            elif state == "STARVED":
                starved[i] += e - a
            else:
                down[unit, i] += e - a
                if unit != "FIN":
                    stops.append((i, unit, cat, a - i * L, e - a, cont))
            a, i, cont = e, i + 1, 1
    cnt = {}
    for t, c, r in line.parts:
        k = (c, min(int(t // L), nslots - 1))
        cnt.setdefault(k, {"good": 0, "rework": 0, "scrap": 0})[r] += 1
    fin = {}
    for t, c in line.fin:
        i = min(int(t // L), nslots - 1)
        fin[i, c] = fin.get((i, c), 0) + 1
    shift_rows, fin_rows, leg_rows = [], [], []
    leg, cause = cfg["leg_size"], cfg["assignable_cause"]
    rl = line.rng("legsize")
    for i in range(nslots):
        day, date, sh = slot(i)
        for c, p in cfg["cells"].items():
            k = cnt.get((c, i), {"good": 0, "rework": 0, "scrap": 0})
            total = sum(k.values())
            arc = total * p["ideal_arc_min"]
            arc = min(arc, run[c, i])
            shift_rows.append(dict(day=day, date=date, shift=sh, cell=c, planned_production_min=L,
                run_min=round(run[c, i], 3), downtime_min=round(down[c, i], 3), ideal_cycle_min=p["ideal_cycle_min"],
                total_count=total, first_pass_good=k["good"], rework=k["rework"], scrap=k["scrap"],
                arc_on_min=round(arc, 3), energy_kwh=round(arc / 60 * u["arc_power_kw"] + (L - arc) / 60 * u["idle_power_kw"], 3),
                wire_kg=round(arc * u["wire_kg_per_arc_min"], 3), gas_m3=round(arc * u["gas_m3_per_arc_min"], 3)))
            sh_mm = cause["leg_shift_mm"] if c == cause["cell"] and cause["from_day"] <= day <= cause["to_day"] else 0
            leg_rows.append(dict(day=day, date=date, shift=sh, cell=c,
                **{f"leg_{j+1}_mm": round(rl.gauss(leg["nominal_mm"] + sh_mm, leg["sd_mm"]), 2) for j in range(leg["n"])}))
        fin_rows.append(dict(day=day, date=date, shift=sh, planned_production_min=L, run_min=round(run["FIN", i], 3),
            downtime_min=round(down["FIN", i], 3), starved_min=round(starved[i], 3),
            finished_A=fin.get((i, "A"), 0), finished_B=fin.get((i, "B"), 0)))
    stop_rows = []
    for n, (i, c, cat, off, dur, cont) in enumerate(stops, 1):
        day, date, sh = slot(i)
        stop_rows.append(dict(stop_id=n, day=day, date=date, shift=sh, cell=c, category=cat,
                              start_min=round(off, 3), duration_min=round(dur, 3), continued=cont))
    return {"shift_log": shift_rows, "stop_log": stop_rows, "finishing_log": fin_rows, "leg_size": leg_rows}


def write_csv(tables, folder=DATA):
    folder.mkdir(parents=True, exist_ok=True)
    for name, rows in tables.items():
        with open(folder / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)


if __name__ == "__main__":
    cfg = load_config()
    line = simulate(cfg, cfg["seed"])
    write_csv(to_tables(line))
    print(json.dumps(summary(line), indent=1))
