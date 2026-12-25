# P001 · Robotic Welding Performance Intelligence

**Independent Engineering Study: Simulated Manufacturing Cell.** Every number comes from an invented line. No company data, no robot control, no advice on welding parameters.

**Question.** Why is a welding cell's capacity low, and which fix is worth paying for once throughput, downtime, cost and the next station are considered?

**Answer in this model.** Halving the largest stop cause looks like 101 extra parts per 30 days on the downtime chart. The full line ships 31 ± 5 more. The ranking of fixes reverses if the next station is only 10% faster than assumed, so check that limit before ranking anything.

## Run it

Needs Python 3.10 or newer. The model uses only the standard library. `pytest` is needed for the tests, and Node.js for one of them (skipped when missing).

```bash
python3 APP/run_all.py
```

```bash
python3 -m pytest TESTS
```

Then open `APP/web/tool.html` in a browser. No server is needed. Rebuilding takes under a minute and needs well under 8 GB of memory.

## Files

| Path | What it is |
|---|---|
| `APP/config.json` | Every assumption in one place. Change values here |
| `APP/simulate.py` | Discrete-event model and dataset generator |
| `APP/kpi.py` | OEE, cost and Pareto, plus the same KPIs as SQL views |
| `APP/scenario.py` | Quick estimates against 40 paired simulation runs |
| `APP/inversion.py` | Eight attempts to break the conclusion |
| `APP/maintenance.py` | Tip-life fit and change-interval prototype |
| `APP/predictive.py` | Wear-signal prediction against three simpler policies |
| `APP/weldcost.py` | Cost per joint and lifecycle cost of a robot cell |
| `APP/sixsigma.py` | Control charts, capability, DPMO |
| `APP/web/` | Case study, interactive tool and calculators |
| `DATA/` | CSV tables, result files, `p001.db` (SQLite) |
| `TESTS/` | Automated tests, browser test, claim checker, screenshots |
| `RESEARCH.md` · `VALIDATION.md` · `INVERSION_REVIEW.md` · `DMAIC.md` · `WHITEPAPER.md` · `DATA_DICTIONARY.md` | Dossier |

## Known limits
See section 6 of `VALIDATION.md`. The most important one: nothing here has been tested in a factory.
