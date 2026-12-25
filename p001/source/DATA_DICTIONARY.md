# Data dictionary

All times are minutes of planned production time. Breaks (30 min per 480 min shift) are already removed, so one shift = 450 min.

## shift_log.csv (one row per day, shift, cell)
| Column | Unit | Meaning |
|---|---|---|
| day, date, shift, cell | - | Production day 1 to 30, calendar date (Monday to Saturday), shift 1 or 2, cell A or B |
| planned_production_min | min | Time the cell was scheduled to make parts |
| run_min | min | Time the cell was running, including slow running and stops too short to be logged |
| downtime_min | min | All logged stops, including time blocked by finishing. `run + downtime = planned` |
| ideal_cycle_min | min/part | Best repeatable cycle time |
| total_count | parts | Parts completed at the cell in the shift |
| first_pass_good / rework / scrap | parts | Good without repair / repaired and accepted / lost. They add up to total_count |
| arc_on_min | min | Welding arc on. Estimated as parts x ideal arc time, never above run_min |
| energy_kwh, wire_kg, gas_m3 | kWh, kg, m3 | Calculated from arc-on time with the rates in `config.json` |

## stop_log.csv (one row per stop, split at shift ends)
| Column | Unit | Meaning |
|---|---|---|
| stop_id | - | Running number |
| category | - | One of seven causes, or `Blocked by finishing` |
| start_min, duration_min | min | From shift start, breaks removed |
| continued | 0/1 | 1 when the stop carried over from the previous shift. Count events only where 0; sum minutes over all rows |

## finishing_log.csv
run_min, downtime_min and starved_min per shift, and finished_A / finished_B. The three times add up to planned time.

## leg_size.csv
Five fillet leg length readings per shift and cell, in mm. Teaching data for control charts and capability.

## Definitions that change the answer
- **Planned stop:** breaks only. Outside planned production time.
- **Short stop:** not logged. It lowers performance, not availability.
- **Blocked:** the cell has a finished part and nowhere to put it. Counted as downtime, and reported separately because the cell did not cause it.
- **Quality:** first pass only. A reworked part is accepted by the customer but still counts against quality.
- **Cost per accepted part:** divides by good + reworked parts. Base material is excluded.
