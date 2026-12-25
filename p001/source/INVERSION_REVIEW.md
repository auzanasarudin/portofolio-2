# Inversion review (Stage 6)

Written by Claude playing four sceptical roles. It does not replace an outside reviewer. Verdicts: **Fixed**, **Tested**, **Open**.

## Manufacturing manager
| Challenge | Check | Verdict |
|---|---|---|
| OEE can go up while shipments do not | Whole-line simulation: 101 expected, 31 shipped | Tested |
| More output has no value without demand | Demand field in the tool. With demand at or below today's output, every option loses its running cost | Tested |
| Your operators and crane are free and always present | Not modelled as shared resources | **Open** |
| Higher arc-on must mean better | Arc-on share excludes quality and shipping. Shown separately from OEE | Fixed |

## Reliability engineer
| Challenge | Check | Verdict |
|---|---|---|
| "Predictive" was only scheduled replacement | True for the first version. `predictive.py` now estimates time left from a wear signal | Fixed |
| Is prediction better than something simpler? | On 400 unseen units: limit rule $0.42, trend $0.45, fixed age $0.72 per arc hour. The simple limit wins | Tested |
| Failures without warning | Trend saves only about 5% against a schedule | Tested |
| Less downtime, but more maintenance cost? | Upkeep of the liner upgrade ($2,400 a year) is charged. It nets about $2,400 a year in the base case, and any extra upkeep above that erases it | Tested |
| Stop rates come from no published source | None found for robotic arc welding cells | **Open** |

## Quality engineer
| Challenge | Check | Verdict |
|---|---|---|
| Combined charts hide one machine | Planted fault in cell B is found only on its own chart | Fixed |
| The gauge was never tested | No physical gauge exists in this study | **Open**: Gage R&R first on a real cell |
| Faster finishing may skip inspection | The model cannot see this. Stated as a limit on the page | **Open** |
| Capability on an unstable process | Tool and exercise say not to report it for cell B | Fixed |

## Finance reviewer
| Challenge | Check | Verdict |
|---|---|---|
| Costs and margins are invented | Labelled as assumptions and editable | **Open** until a real case |
| No discounting in payback | True. The lifecycle calculator uses a discount rate; options still use simple payback | **Open**: exercise 26(e) |
| A 30-part gain cannot be seen in one month | Month-to-month spread is 41 parts. A plain before/after test needs 30 months each side | Tested |
| One wrong input reverses the choice | 3 of 8 changed cases reverse it. The conclusion was narrowed | Fixed |

## Safety
No reduction in stops may bypass a guard, an interlock or an inspection. The model has no safety variable, so it cannot approve any change. A real pilot needs a risk assessment by a competent person.
