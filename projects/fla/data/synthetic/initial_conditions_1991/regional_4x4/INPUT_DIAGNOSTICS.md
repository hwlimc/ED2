# 4×4 example: input and initialization check

This checks the synthetic **one-day pilot**. It verifies file-to-polygon mapping and basic numerical state, not scientific realism.

Model initial state: `scratch/fla/outputs/initial-conditions-region-4x4/history-S-1991-01-01-000000-g01.h5`

Model state after one day: `scratch/fla/outputs/initial-conditions-region-4x4/history-S-1991-01-02-000000-g01.h5`

Report generated: 2026-12-12T23:19:16+01:00

## Checks

- PASS: both restart files contain 16 polygons and finite key state variables.
- PASS: all 16 polygons match distinct cell coordinates and their input patch carbon pools.
- PASS: initial aboveground biomass, stem density, and top-layer soil water are positive/finite.

## Each polygon at initialization

| Cell | Latitude | Longitude | Input stems/ha | ED2 AGB kg C/m² | Input slow C kg C/m² | ED2 top soil water m³/m³ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| r1c1 | 64.048 | 19.658 | 750 | 1.24 | 4.00 | 0.226 |
| r1c2 | 64.048 | 19.686 | 780 | 1.57 | 4.30 | 0.226 |
| r1c3 | 64.048 | 19.714 | 810 | 1.95 | 4.60 | 0.226 |
| r1c4 | 64.048 | 19.742 | 840 | 2.39 | 4.90 | 0.226 |
| r2c1 | 64.076 | 19.658 | 800 | 1.70 | 4.80 | 0.226 |
| r2c2 | 64.076 | 19.686 | 830 | 2.10 | 5.10 | 0.226 |
| r2c3 | 64.076 | 19.714 | 860 | 2.56 | 5.40 | 0.226 |
| r2c4 | 64.076 | 19.742 | 890 | 3.08 | 5.70 | 0.226 |
| r3c1 | 64.104 | 19.658 | 850 | 2.26 | 5.60 | 0.226 |
| r3c2 | 64.104 | 19.686 | 880 | 2.74 | 5.90 | 0.226 |
| r3c3 | 64.104 | 19.714 | 910 | 3.29 | 6.20 | 0.226 |
| r3c4 | 64.104 | 19.742 | 940 | 3.90 | 6.50 | 0.226 |
| r4c1 | 64.132 | 19.658 | 900 | 2.94 | 6.40 | 0.226 |
| r4c2 | 64.132 | 19.686 | 930 | 3.51 | 6.70 | 0.226 |
| r4c3 | 64.132 | 19.714 | 960 | 4.15 | 7.00 | 0.226 |
| r4c4 | 64.132 | 19.742 | 990 | 4.86 | 7.30 | 0.226 |

## Interpretation

- Initialized ED2 aboveground biomass spans 1.24–4.86 kg C/m². These differences come from invented cohort values, not inventory observations.
- Soil water spans 0.226–0.226 m³/m³ at initialization; one common `SLMSTR` profile is used.
- The CSV has 32 input cohorts; ED2 reports 64 cohorts in its initial restart. The reason for this difference has not been diagnosed, so the extra cohorts must not be interpreted as measured trees.
- Every patch currently has `dtype=2`, the ED2.2 forest-plantation category. PFT 8 is a late-conifer class using black-spruce parameters in this source version. Neither choice is validated for the Swedish catchment.
- `height`, `bdead`, and `balive` in the cohort CSV do not set model height or biomass in this mode; ED2 recalculates them from DBH and PFT.
- Regional per-site sand, clay, SOC fraction, pH, CEC, and bulk-density differences in the site CSV are not established as active soil-physics differences in this run. The common ED2IN soil settings and one-cell meteorology remain major limits.
- A one-day successful run cannot establish realistic growth, carbon and water balance, hydrological routing, or agreement with field observations. Those need measured inputs and longer diagnostic simulations.
