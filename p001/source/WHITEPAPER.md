# When the Downtime Pareto Misleads: Ranking Improvements in a Welding Line with a Near-Balanced Next Station

Auzan Asarudin · Independent Engineering Study, Simulated Case · Complete draft for editorial and technical review

## Abstract
Teams often rank improvement work by hours of downtime. This study tests that habit on a simulated line of two robotic welding cells, a 12-part buffer and one finishing station. Halving the largest stop cause was expected to add 101 parts per 30 days. Forty paired simulation runs gave 31 (95% interval 27 to 36). A simple capacity cap predicted 12, so it erred the other way. When finishing ran at 80% of its base cycle time the simulated gain rose to 96, close to the first figure. Under eight altered conditions the preferred investment changed in three. Downtime ranking is a good guide only when the next station has clear spare capacity.

## 1. Introduction
Overall equipment effectiveness (OEE) describes one machine. Reviews have extended it to lines and factories [2], and its weak link to money and productivity is documented [3]. Factory-level measures exist for connected systems [4], and effectiveness measures have been combined with simulation before [5]. A field sample of about 20 cases found a mean near 55% [1], close to the 57.5% of the synthetic data used here.

Kang and others [9] show the same effect on a modelled automotive door line: 30% less downtime at the bottleneck raised output by 2.6%, and the bottleneck moved.

What the practitioner still lacks is a small case that can be opened, rerun and broken. This paper supplies one and asks two questions. How wrong can a downtime ranking be about shipped parts? Under which conditions is it right?

The mechanism itself is not new: it follows from the theory of constraints and of production lines with finite buffers [8]. The contribution is a worked, open measurement of its size, including the cases where the author's own first conclusion failed.

## 2. Model
| Element | Setting |
|---|---|
| Horizon | 30 days, 2 shifts, 450 planned minutes each (27,000 min) |
| Welding cells | Ideal cycles 10 and 14 min, slower running and short stops on top |
| Stops | Seven causes. Random in running time, lognormal length |
| Buffer | 12 parts. A cell with a finished part and no space is blocked |
| Finishing | 8 or 9.5 min per part, fails every 500 running minutes on average, for 40 min |
| Quality | Scrap and rework at fixed rates, with one planted fault in cell B on days 19 to 23 |

All inputs are in `APP/config.json`. None comes from a company. No published breakdown of stop causes for robotic arc welding cells was found, so the stop rates are assumptions.

## 3. Method
**Naive estimate.** Recovered minutes times observed output per planned minute.

**Capped estimate.** Output is the smaller of cell potential and finishing potential, before and after the change.

**Reference.** The mean paired difference over 40 replications with common random numbers [6], which removes much of the noise shared by both versions. Seeds differ from those used to create the dataset.

**Economics.** Net gain per year = extra parts × margin × 250/30 − running cost. Payback = one-off cost / net gain. No tax or discounting.

**Verification** follows the distinction made by Sargent [7]. The model was compared with a hand calculation, limiting cases with no stops, the theoretical availability of an unblocked cell (0.727), conservation of parts, and a zero-change run that must return zero. The KPI code exists in Python, SQL and JavaScript, and a test fails if they disagree. Validation against a real line has not been done.

## 4. Results
### 4.1 Four options and one combination
Extra finished parts per 30 days, and net gain per year under the assumed costs.

| Option | Naive | Capped | Simulated ± 95% | Net per year ± 95% |
|---|---|---|---|---|
| Wait for parts −50% | 101 | 12 | 31 ± 5 | $2,410 ± 914 |
| Fixture stops −50% | 66 | 12 | 25 ± 4 | $4,729 ± 852 |
| Wire feed and tip stops −60% | 59 | 12 | 20 ± 3 | $2,425 ± 712 |
| Finishing cycle −20% | 0 | 0 | 113 ± 9 | $14,539 ± 1,852 |
| Wait −50% and finishing −20% | n/a | n/a | 209 ± 9 | $30,205 ± 1,981 |

The combined effect exceeds the sum of the separate ones (145). On average the cells and finishing are within 1% of each other, so random stops alternate which one limits output. Relieving either helps a little. Relieving both helps a lot.

### 4.2 When the downtime chart is right
| Finishing cycle against base | Extra parts from halving the wait |
|---|---|
| 60% | 99 ± 3 |
| 70% | 99 ± 3 |
| 80% | 96 ± 4 |
| 90% | 85 ± 5 |
| 100% | 31 ± 5 |
| 110% | 2 ± 2 |
| 120% | -2 ± 1 |

### 4.3 Attempts to overturn the ranking
New random seeds, 40 pairs per case.

| Changed condition | Kitting cart, net per year | Faster finishing, net per year | Better |
|---|---|---|---|
| Base case, new random seeds | $2,269 | $14,975 | Finishing |
| Buffer 4 parts | $4,905 | $21,505 | Finishing |
| Buffer 40 parts | −$763 | $8,946 | Finishing |
| Stop durations twice as variable | $3,713 | $20,609 | Finishing |
| Finishing breaks down twice as often | −$1,341 | $41,995 | Finishing |
| Finishing almost never breaks down | $11,559 | −$5,662 | Kitting cart |
| Finishing 10% faster than assumed | $13,804 | −$2,650 | Kitting cart |
| Finishing 20% faster than assumed | $15,459 | −$7,124 | Kitting cart |

The first conclusion, "fix finishing first", did not survive. A 10% error in one cycle time reverses it.

## 5. Discussion
**Three zones.** Finishing clearly faster: use the downtime chart. Finishing clearly slower: leave the cells alone. Within about 10%: simulate or pilot. The 10% width comes from this model and buffer size. It is not a general constant.

**Proof is harder than prediction.** Monthly output has a standard deviation of 41 parts from chance alone, more than the 30-part gain. A plain before/after comparison would need about 30 months on each side for 80% power. Daily data or a parallel cell is more practical.

**Simple rules deserve a fair test.** In a companion model of feeder wear, a trend forecast cost $0.45 per arc hour on 400 unseen units, against $0.72 for a fixed schedule and $0.42 for a plain limit on the reading. The more advanced method was better than habit and worse than the simplest alternative.

**For the plant manager.** Before approving a downtime project, measure the true cycle time and stops of the next station for two weeks. It costs little and settles the assumption that matters most here.

## 6. Limits
1. Inputs are assumed. Intervals cover random variation, not wrong assumptions.
2. Failure rates in the line model are constant. Wear, learning and shift effects are absent.
3. Operators and cranes are not shared resources, and demand is unlimited.
4. Effects on inspection and safety are outside the model.
5. OEE uses first-pass quality and counts blocked time as a loss. Counting rework as good would give 60.9% instead of 57.5%.
6. References are cited at the level of their abstracts, except [9], which was read in full.
7. There is no industrial data, so the evidence is simulated only.

## 7. Conclusion
A downtime Pareto ranks losses. It ranks improvements only when the next station has room. Near balance, neither the chart nor a simple cap predicted the gain, and a 10% error in one input reversed the investment choice. Data, code and tests are open for others to repeat or refute.

## Reproduce
`python3 APP/run_all.py`, then `python3 -m pytest TESTS` and `python3 TESTS/check_claims.py`.

## References
1. Ljungberg (1998) doi:10.1108/01443579810206334
2. Muchiri & Pintelon (2008) doi:10.1080/00207540601142645
3. Bengtsson, Andersson & Ekström (2020) doi:10.3233/ATDE200141
4. Muthiah & Huang (2007) doi:10.1080/00207540600786731
5. Huang et al. (2003) doi:10.1080/0020754021000042391
6. Clark (1990) doi:10.1109/WSC.1990.129543
7. Sargent (2007) doi:10.1109/WSC.2007.4419595
8. Li & Meerkov (2009) doi:10.1007/978-0-387-75579-3
9. Kang et al. (2016) doi:10.1080/00207543.2015.1136082
