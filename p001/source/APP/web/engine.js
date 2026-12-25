/* Browser KPI engine. Written separately from kpi.py; TESTS/test_p001.py checks that both agree. */
(function (root) {
  'use strict';
  var TEXT = { date: 1, cell: 1, category: 1 };
  function parseCSV(text) {
    var rows = [], row = [], v = '', q = false, i, c;
    text = text.replace(/^\uFEFF/, '');
    for (i = 0; i < text.length; i++) {
      c = text[i];
      if (q) { if (c === '"') { if (text[i + 1] === '"') { v += '"'; i++; } else q = false; } else v += c; }
      else if (c === '"') q = true;
      else if (c === ',') { row.push(v); v = ''; }
      else if (c === '\n') { row.push(v); rows.push(row); row = []; v = ''; }
      else if (c !== '\r') v += c;
    }
    if (v || row.length) { row.push(v); rows.push(row); }
    var head = (rows.shift() || []).map(function (h) { return h.trim(); });
    return rows.filter(function (r) { return r.join('').trim(); }).map(function (r) {
      var o = {};
      head.forEach(function (h, j) { o[h] = TEXT[h] ? (r[j] || '').trim() : (r[j] === undefined || r[j].trim() === '' ? NaN : Number(r[j])); });
      return o;
    });
  }
  var sum = function (a, f) { return a.reduce(function (t, r) { return t + (typeof f === 'string' ? r[f] : f(r)); }, 0); };
  var div = function (a, b) { return b ? a / b : null; };
  var isBlocked = function (x) { return x.category.indexOf('Blocked') === 0; };
  var key = function (r) { return r.day + '|' + r.shift + '|' + r.cell; };
  var NEED = {
    shift: ['day', 'shift', 'cell', 'planned_production_min', 'run_min', 'downtime_min', 'ideal_cycle_min', 'total_count', 'first_pass_good', 'rework', 'scrap', 'arc_on_min', 'energy_kwh', 'wire_kg', 'gas_m3'],
    stop: ['day', 'shift', 'cell', 'category', 'duration_min', 'continued']
  };
  function columns(rows, kind) {
    if (!rows.length) return ['The ' + kind + ' file has no rows.'];
    return NEED[kind].filter(function (c) { return !(c in rows[0]); }).map(function (c) { return 'The ' + kind + ' file is missing the column "' + c + '".'; });
  }
  function validate(shifts, stops) {
    if (!shifts.length) return ['shift_log is empty'];
    var e = [], by = {}, seen = {};
    stops.forEach(function (s) { if (!(s.duration_min >= 0)) e.push('A stop on day ' + s.day + ' has a missing or negative duration.'); by[key(s)] = (by[key(s)] || 0) + s.duration_min; });
    shifts.forEach(function (r) {
      var w = 'Day ' + r.day + ', shift ' + r.shift + ', cell ' + r.cell + ': ';
      if (seen[key(r)]) e.push(w + 'listed twice.'); seen[key(r)] = 1;
      if (NEED.shift.slice(3).some(function (c) { return !(r[c] >= 0); })) { e.push(w + 'a value is missing or negative.'); return; }
      if (Math.abs(r.run_min + r.downtime_min - r.planned_production_min) > .05) e.push(w + 'run + downtime does not equal planned production time.');
      if (Math.abs((by[key(r)] || 0) - r.downtime_min) > .05) e.push(w + 'the stop log does not add up to downtime.');
      if (r.first_pass_good + r.rework + r.scrap !== r.total_count) e.push(w + 'good + rework + scrap does not equal total.');
      if (r.arc_on_min > r.run_min + .05) e.push(w + 'arc-on time exceeds run time.');
    });
    return e;
  }
  function kpis(S, T, cost) {
    var ppt = sum(S, 'planned_production_min'), run = sum(S, 'run_min'), total = sum(S, 'total_count');
    var good = sum(S, 'first_pass_good'), rw = sum(S, 'rework'), sc = sum(S, 'scrap'), arc = sum(S, 'arc_on_min'), kwh = sum(S, 'energy_kwh');
    var ideal = sum(S, function (r) { return r.ideal_cycle_min * r.total_count; });
    var blocked = sum(T.filter(isBlocked), 'duration_min');
    var ev = function (c) { return T.filter(function (x) { return x.category === c && !x.continued; }).length; };
    var A = div(run, ppt), P = div(ideal, run), Q = div(good, total), ok = A !== null && P !== null && Q !== null;
    var b = {
      'Labour': ppt / 60 * cost.labour_per_h, 'Machine': ppt / 60 * cost.machine_per_h,
      'Consumables': sum(S, 'wire_kg') * cost.wire_per_kg + sum(S, 'gas_m3') * cost.gas_per_m3 + ev('Wire feed / contact tip') * cost.tip_per_event,
      'Energy': kwh * cost.energy_per_kwh, 'Repair': ev('Robot alarm / collision') * cost.repair_per_alarm_event,
      'Rework and scrap': rw * cost.rework_per_part + sc * cost.scrap_per_part
    };
    var tot = Object.keys(b).reduce(function (t, k) { return t + b[k]; }, 0), acc = good + rw;
    return {
      planned_h: ppt / 60, run_h: run / 60, availability: A, performance: P, quality: Q, oee: ok ? A * P * Q : null,
      oee_excl_blocking: ok && ppt !== blocked ? run / (ppt - blocked) * P * Q : null,
      arc_on_ratio: div(arc, run), arc_on_of_planned: div(arc, ppt), total: total, first_pass_good: good, rework: rw, scrap: sc, accepted: acc,
      good_per_planned_h: div(good, ppt / 60), blocked_h: blocked / 60, cost_total: tot, cost_breakdown: b,
      cost_per_accepted: div(tot, acc), kwh_per_accepted: div(kwh, acc),
      warnings: P !== null && P > 1 ? ['Performance is above 100%. Check the ideal cycle time or the part counts.'] : []
    };
  }
  function pareto(T) {
    var d = {}, tot = sum(T, 'duration_min'), cum = 0;
    T.forEach(function (x) { var v = d[x.category] || (d[x.category] = [0, 0]); v[0] += x.duration_min; v[1] += x.continued ? 0 : 1; });
    return Object.keys(d).sort(function (a, b) { return d[b][0] - d[a][0]; }).map(function (k) { cum += d[k][0]; return { category: k, hours: d[k][0] / 60, events: d[k][1], share: d[k][0] / tot, cumulative: cum / tot }; });
  }
  /* Parts per planned minute the downstream station can take when it is never starved. */
  function finishingCapacity(F) {
    var p = sum(F, 'planned_production_min');
    return div(sum(F, 'finished_A') + sum(F, 'finished_B'), p - sum(F, 'starved_min'));
  }
  /* capPerMin: downstream limit in parts per planned minute, or null when unknown. */
  function estimate(S, T, opt, capPerMin) {
    var cells = S.map(function (r) { return r.cell; }).filter(function (c, i, a) { return a.indexOf(c) === i; });
    var p0 = 0, p1 = 0, naive = 0, saved = 0, line = 0;
    cells.forEach(function (c) {
      var s = S.filter(function (r) { return r.cell === c; }), t = T.filter(function (x) { return x.cell === c; });
      var run = sum(s, 'run_min'), ppt = sum(s, 'planned_production_min'), out = sum(s, 'total_count') - sum(s, 'scrap');
      var own = sum(s, 'downtime_min') - sum(t.filter(isBlocked), 'duration_min');
      var save = opt.reduction * sum(t.filter(function (x) { return x.category === opt.target; }), 'duration_min');
      line = Math.max(line, ppt);
      if (!run) return;
      p0 += out / run * ppt * run / (run + own); p1 += out / run * ppt * run / (run + own - save);
      naive += save * out / ppt; saved += save;
    });
    var cap = capPerMin === null || capPerMin === undefined ? Infinity : capPerMin * line;
    return { saved_h: saved / 60, naive: naive, capped: Math.min(p1, cap) - Math.min(p0, cap), cells_potential: p0, cells_after: p1, downstream_capacity: cap };
  }
  function pChart(def, n, base) {
    var b = Math.min(base || n.length, n.length), s = function (a) { return a.slice(0, b).reduce(function (x, y) { return x + y; }, 0); };
    var pb = div(s(def), s(n)) || 0;
    return { pbar: pb, points: n.map(function (m, i) { var e = m ? 3 * Math.sqrt(pb * (1 - pb) / m) : 0, p = m ? def[i] / m : null, u = pb + e, l = Math.max(0, pb - e); return { p: p, n: m, ucl: u, lcl: l, signal: p !== null && (p > u || p < l) }; }) };
  }
  /* Age-replacement model: expected cost per arc-hour when a tip is changed at age T or at failure. */
  function tipCostRate(T, beta, eta, planned, failure) {
    var n = 400, h = T / n, R = function (t) { return Math.exp(-Math.pow(t / eta, beta)); }, a = .5 + R(T) / 2;
    for (var i = 1; i < n; i++) a += R(i * h);
    return (planned * R(T) + failure * (1 - R(T))) / (a * h);
  }
  /* Cost of one fillet-welded joint. Same formulas as weldcost.py. */
  function joint(i) {
    var g = i.leg_mm * i.leg_mm / 2 * i.length_mm * 7.85e-3 * (1 + i.excess), arc = g / (i.deposition_kg_h * 1000 / 60), tot = arc / i.arc_on, kwh = (arc * i.arc_kw + (tot - arc) * i.idle_kw) / 60;
    var c = { 'Labour and machine': tot / 60 * i.labour_machine_per_h, 'Wire': g / 1000 / i.wire_yield * i.wire_per_kg, 'Shielding gas': arc * i.gas_l_min / 1000 * i.gas_per_m3, 'Energy': kwh * i.energy_per_kwh };
    var t = Object.keys(c).reduce(function (a, k) { return a + c[k]; }, 0);
    return { weld_g: g, arc_min: arc, total_min: tot, kwh: kwh, kgco2: kwh * i.kgco2_per_kwh, cost: c, total: t, per_m: t / i.length_mm * 1000 };
  }
  /* Equivalent annual cost of a robot cell if it is kept n years. */
  function lifecycle(i) {
    var out = [], pv = i.price + i.install, r = i.rate;
    for (var n = 1; n <= i.years; n++) {
      pv += (i.operating + i.maintenance * Math.pow(1 + i.growth, n - 1)) / Math.pow(1 + r, n);
      out.push((pv - i.price * Math.pow(1 - i.value_loss, n) / Math.pow(1 + r, n)) * (r ? r / (1 - Math.pow(1 + r, -n)) : 1 / n));
    }
    var low = Math.min.apply(0, out);
    return { eac: out, economic_life: out.indexOf(low) + 1, lowest: low };
  }
  /* Straight line through the last readings: hours left until the limit, or null. */
  function rul(y, step, limit, win) {
    y = y.slice(-win); if (y.length < win) return null;
    var mx = (win - 1) * step / 2, my = y.reduce(function (a, b) { return a + b; }, 0) / win, sxy = 0, sxx = 0;
    y.forEach(function (v, i) { sxy += (i * step - mx) * (v - my); sxx += (i * step - mx) * (i * step - mx); });
    return sxy <= 0 ? null : Math.max(0, (limit - my) / (sxy / sxx) - ((win - 1) * step - mx));
  }
  var api = { joint: joint, lifecycle: lifecycle, rul: rul, tipCostRate: tipCostRate, parseCSV: parseCSV, columns: columns, validate: validate, kpis: kpis, pareto: pareto, finishingCapacity: finishingCapacity, estimate: estimate, pChart: pChart, sum: sum };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.P001 = api;
})(this);
