# P001 as a Six Sigma project (DMAIC)

Simulated case. Use it as the worked example for the Six Sigma track.

## Define
- **Problem:** cells A and B run at 57.5% OEE; 94% of parts are right first time.
- **Y:** finished parts per 30 days. **Secondary Y:** share of parts not right first time.
- **Scope:** welding, buffer, finishing. Out of scope: robot programs, welding parameters, sales.
- **SIPOC:** cut parts → fit-up, weld, buffer, finish → shipped part. Customer: assembly.

## Measure
- Operational definitions: `DATA_DICTIONARY.md`.
- Measurement system: **not done.** Synthetic data has no gauge. On a real cell, run a Gage R&R on leg size and an agreement study on stop codes first.
- Baseline from `DATA/`: 183 of 2,841 parts not right first time = 64,414 DPMO with one opportunity per part.

## Analyse
- Control chart per cell: B is out of limits on days 19, 20, 22 and 23. A is stable.
- Leg size in B shifts on days 19 to 23. Two signals on the same days point to one cause.
- Pareto by hours, then the constraint check. The two rank causes differently.

## Improve
- Four options tested in 40 paired runs. Best single option in the base case: finishing.
- Pilot proposal: confirm finishing's true cycle time and stops for two weeks **before** spending on either.

## Control
- p-chart per cell per day, limits from a stable baseline.
- Reaction plan: signal → hold parts → check wire, tip, fixture, material batch → record the cause.
- Review the constraint monthly. It moves after every improvement.

## Your exercise
1. Calculate the DPMO and sigma level by hand, then compare with `sixsigma.dpmo`.
2. Build the leg-size chart in Excel from `leg_size.csv` and find the shift without looking above.
3. Write why capability for cell B over all 30 days must not be reported.
4. Design a 2-factor experiment you could run safely on fixtures, not on welding parameters.
