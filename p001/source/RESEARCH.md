# P001 research dossier

Evidence tags: **[F]** published fact · **[A]** my assumption · **[H]** hypothesis · **[S]** simulated result.

## 1. Problem definition
A robotic welding area reports low OEE. The usual response ranks stops by hours lost and works on the longest bar. The dossier asks whether that ranking also ranks the value of the fixes.

## 2. Literature review
| # | Source | What it gives this project | Checked |
|---|---|---|---|
| 1 | Ljungberg (1998), IJOPM 18(5) 495-507, doi:10.1108/01443579810206334 | [F] About 20 cases averaged near 55% OEE; focus tends to go to breakdowns over speed losses. Used to sanity-check the synthetic level (57.5%) | Abstract |
| 2 | Muchiri & Pintelon (2008), IJPR 46(13) 3517-3535, doi:10.1080/00207540601142645 | [F] Review of OEE and its variants | Abstract |
| 3 | Bengtsson, Andersson, Ekström (2020), doi:10.3233/ATDE200141 | [F] OEE misconceptions, including no link to money | Abstract |
| 4 | Muthiah & Huang (2007), IJPR 45(20) 4753-4769, doi:10.1080/00207540600786731 | [F] Factory-level effectiveness and bottleneck detection | Abstract |
| 5 | Huang et al. (2003), IJPR 41(3) 513-527, doi:10.1080/0020754021000042391 | [F] Effectiveness metrics combined with simulation: closest method to this one | Abstract |
| 6 | Roser, Nakano, Tanaka (2001, 2002), WSC, doi:10.1109/WSC.2001.977398 and 10.1109/WSC.2002.1166360 | [F] Practical and shifting bottleneck detection | Abstract |
| 7 | Li & Meerkov (2009), Production Systems Engineering, doi:10.1007/978-0-387-75579-3 | [F] Theory of serial lines with unreliable machines and finite buffers | DOI |
| 8 | Sargent (2007), WSC 124-137, doi:10.1109/WSC.2007.4419595; Law (2022), WSC 1283-1295, doi:10.1109/WSC57314.2022.10015411 | [F] How to verify and validate simulation models | Sargent: abstract; Law: DOI |
| 9 | Clark (1990), WSC 367-371, doi:10.1109/WSC.1990.129543 | [F] Common random numbers for comparing alternatives | Abstract |
| 10 | Peta et al. (2024), Sustainability 16(7) 2837, doi:10.3390/su16072837 | [F] Energy use of robotic welding stations. For the next version | Full text |
| 11 | Kang et al. (2016), IJPR 54(21) 6333-6350, doi:10.1080/00207543.2015.1136082 | [F] KPI hierarchy for operations management | Full text |

**Reading status:** abstracts of items 1 to 6, 8 (Sargent) and 9 were read. Items 10 and 11 were read in full. Item 7 and Law (2022) are confirmed by DOI only. No other paper was read in full, so claims stay at abstract level.

**Correction:** item 10 simulates the energy of *robot motion* for an aluminium bicycle frame (48 to 81 kWh per month; a rotating positioner cut welding time 14% and energy 10%). It does not measure the welding power source, so it cannot support the 9 kW arc power assumed here.

**What the full text of item 11 adds:**
- It counts blockage and starvation against availability, as this study does (57.5%). Leaving blocked time out gives 59.4%.
- It counts reworked parts as good in OEE, and notes that the ISO 22400-2 quality ratio does not. This study uses first-pass quality. With rework counted as good, OEE would be 60.9% instead of 57.5%. State the definition before comparing plants.
- In its modelled automotive door line (10 machines), 30% less downtime at the bottleneck raised line output from 1.146 to 1.176 parts per minute, or 2.6%, and the bottleneck moved. This supports the main argument here: less downtime does not translate one-to-one into output.

**Not obtained:** items 2 and 3. Their hosts were opened on 25 December 2026. HAL showed a bot check, and IOS Press served the abstract page, not the PDF. Open them in a browser: https://hal.science/hal-00512968/document and https://ebooks.iospress.nl/DOI/10.3233/ATDE200141

**Search that found nothing:** no peer-reviewed downtime breakdown for robotic GMAW cells turned up. The stop rates are therefore assumptions, not calibrated values.

## 3. Industry benchmark
| Benchmark | Practice borrowed | Where it appears |
|---|---|---|
| Toyota / Ohno | Produce only what the next process needs; stop on abnormality | Buffer limit, blocked time shown separately |
| Goldratt | Find the constraint, then exploit and elevate it | Option O4 and the sweep |
| Deming | Separate common from special causes | Control chart per cell |
| Roland Busch / Siemens | Test a change in a digital model before the line | Paired simulation |
| FANUC ZDT | Replace on condition, not on habit | Tip-life prototype |
| NIST | Publish data, method and known answers | Open CSV, NIST example in the tests |

## 4. Engineering fundamentals
- Availability = run time / planned production time
- Performance = sum(ideal cycle x total count) / run time
- Quality = first-pass good / total count
- OEE = A x P x Q. For one part type this equals ideal cycle x good count / planned time
- Isolated availability with operation-dependent failures = 1 / (1 + sum(MDT_i / MTBF_i)) = 0.727 here
- Fillet weld metal = leg²/2 x length x density x (1 + excess)
- Hours left = (limit − mean reading) / slope − distance to the last reading
- Equivalent annual cost = net present cost x r / (1 − (1 + r)^−n)
- Weibull reliability R(t) = exp(-(t/eta)^beta). Age-replacement cost rate = [Cp R(T) + Cf (1 - R(T))] / integral of R from 0 to T

Units: minutes, parts, USD, kWh. Money is USD so that readers in several countries can compare.

## 5. Method
Generate → measure → estimate (naive, capped) → simulate 40 paired runs → try to break it → revise.
Seeds: dataset 2027 · scenario tests 9001-9040 · stress tests 20001-20040 · month-to-month noise 30001-30200. No overlap.

## 6. Thesis, counter-theses and revision
**Thesis 1 [H]:** "The largest stop cause is the wrong target; fix finishing first."

| # | Counter-thesis | Test | Verdict |
|---|---|---|---|
| 1 | The result depends on finishing being near its limit | Finishing 10% and 20% faster | **Right.** The kitting cart then wins |
| 2 | A bigger buffer solves it | Buffer 4 and 40 | Ranking holds. A larger buffer makes the cart worth even less |
| 3 | Stops are more irregular in real life | Double the spread of stop length | Ranking holds |
| 4 | Finishing may be more or less reliable | Failures x2 and x0.1 | **Right.** With almost no failures the cart wins |
| 5 | The simulator is simply wrong | Compare with theory and with the naive estimate where that must hold | Agrees: 99 against 101 parts |
| 6 | Synthetic data is too clean | Not testable here | **Open.** Needs a real log |
| 7 | Extra output has no value without demand | Demand field in the tool | **Right.** Every option then loses money |
| 8 | Higher arc-on ratio means better performance | Definition check | Wrong: arc-on says nothing about quality or shipping |
| 9 | Scheduled tip change always helps | Same model with random failures | **Right to doubt.** Cost rose about 4% |

**Thesis 2, after revision [S]:** "Measure how close the next station is to its limit before ranking improvements. Near balance, neither the downtime chart nor a simple capacity cap predicts the gain; simulate or pilot it."

## 7. Economic model
Net gain per year = extra parts x margin x (250 / 30) - running cost. Payback = one-off cost / net gain. No tax, inflation or discounting. All costs and margins are [A].

## 8. Improvement log
| Round | Found | Changed |
|---|---|---|
| 1 | A stop crossing a shift end was counted as two events, which inflated repair and tip cost | Added `continued`; events count once |
| 2 | "Scheduled tip change" contradicted the model, where failures are random | Renamed to a hardware upgrade; built a separate wear-out model |
| 3 | Conclusion reversed with 10% faster finishing | Rewrote the thesis and the page |
| 4 | Fault in cell B invisible on the combined chart | Tool checks every cell separately |
| 5 | Layout overflowed on 320 px phones | Fixed and added to the browser test |
| 6 | Audit against the master plan: welding cost calculator, robot lifecycle and true prediction were missing | Added `weldcost.py`, `predictive.py`, `calculators.html` and 9 tests |
| 7 | Demo script said 11 parts where the tool shows 12 | Corrected; `check_claims.py` now guards published numbers |
