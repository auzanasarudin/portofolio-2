# P001 validation report

**Level reached: analytical and simulated.** Not laboratory or industrial validation.

## 1. Tests run
`python3 -m pytest TESTS` → see `TESTS/last_run.txt` for the real output of the last run.
Browser behaviour: `node TESTS/browser_test.js file://<full path>/APP/web <output folder>` (needs Playwright). It covers filters, empty range, bad uploads, export, the calculators, and page widths of 1200, 390 and 320 px.
Published numbers: `python3 TESTS/check_claims.py`.

## 2. Hand calculation (do this yourself on paper)
One shift: planned 450 min, run 360, stopped 90 (one fixture stop), ideal cycle 10 min, 30 parts of which 27 good, 2 reworked, 1 scrap. Arc-on 180 min, energy 30 kWh, wire 13.5 kg, gas 3.24 m3.

| Step | Working | Result |
|---|---|---|
| Availability | 360 / 450 | 0.800 |
| Performance | 10 x 30 / 360 | 0.8333 |
| Quality | 27 / 30 | 0.900 |
| OEE | 0.8 x 0.8333 x 0.9 | **0.600** |
| Cross-check | 10 x 27 / 450 | 0.600 |
| Labour + machine | 7.5 h x (9 + 14) | 172.50 |
| Consumables | 13.5 x 2.20 + 3.24 x 4.00 | 42.66 |
| Energy | 30 x 0.075 | 2.25 |
| Rework + scrap | 2 x 6 + 1 x 45 | 57.00 |
| Total cost | | **274.41** |
| Cost per accepted part | 274.41 / 29 | **9.46** |

## 3. Known answers used
| Check | Expected | Source |
|---|---|---|
| Individuals chart | centre 50.81, limits 55.8041 and 45.8159 | NIST e-Handbook 6.3.2.2. Limits seen in a search extract; the page itself was not opened |
| 3.4 DPMO | 6 sigma with the 1.5 shift | Common Six Sigma convention |
| Availability, cells unblocked | 0.727 | Formula in RESEARCH.md section 4 |
| No stops, fast finishing | 2,700 and 1,928 parts | 27,000 min / cycle time |
| No stops, slow finishing | 1,350 parts | 27,000 min / 20 min |
| One joint, 1 m, 6 mm leg | 141.3 g, 1.413 min arc, $1.86 | Worked in `test_joint_cost_by_hand` |
| Hours left on a clean wear line | 144 h | (100 − 28) / 0.5 |
| Weibull fit | shape 2.8, scale 9.0 recovered within 3% | Generated data |

## 4. Quality gate from the blueprint
| Gate | Status |
|---|---|
| Matches an independent manual example | Pass |
| No division by zero or negative time | Pass: returns "n/a", validator rejects negatives |
| Time adds up, nothing counted twice | Pass, after fixing the split-stop defect |
| Empty data, all scrap, all-shift stop | Pass |
| Performance above 100% flagged | Pass |
| Simulated results labelled | Pass: banner on both pages, export and data files |
| README explains running and limits | Pass |
| No company data | Pass for this project. The owner should confirm the stop categories are generic enough |

## 5. Internal score (self-assessed, before Auzan's own review)
| Criterion | Weight | Score | Reason |
|---|---|---|---|
| Research quality | 15% | 70 | Sources verified by DOI, but most papers not read in full |
| Engineering correctness | 25% | 85 | Theory and hand checks agree; no outside reviewer yet |
| Data and calculation validation | 20% | 85 | Three implementations agree; no real data |
| Functional demonstration | 15% | 90 | Works on desktop and phone, accepts own data |
| Documentation and reproducibility | 10% | 90 | One command rebuilds everything |
| Business relevance | 10% | 65 | No buyer has seen it |
| Communication quality | 5% | 75 | Before editorial review |
| **Weighted** | | **81** | Critical errors would still block publication |

## 6. Limits
1. All stop rates, cycle times, costs and margins are assumptions.
2. Intervals cover random variation, not wrong assumptions.
3. Failures in the line model are random with constant rate. Wear, learning and shift effects are absent.
4. Operators, cranes and people are not modelled as shared resources.
5. Reworked parts reach finishing without delay.
6. Demand is unlimited unless a limit is entered in the tool.
7. The capability figures use teaching data. Capability is only meaningful when the chart is stable.
8. The CO2 factor (0.80 kg/kWh) is a placeholder. Use the current official figure for the grid in question.

## 7. Before anyone calls this proven
Obtain written permission and an anonymised log → check the data → predict a change → pilot it long enough. With month-to-month noise of 41 parts and a gain of 30, a plain before/after test needs about 30 months on each side at 80% power. Use daily data, a parallel comparison cell or a larger change instead.
