# Catchment research work

> Historical record. The older 100 ha and regional demonstration inputs and namelists have been retired from the working FLA project. The current setup is the Flakaliden single-site factorial described in [`projects/fla/`](../../projects/fla/README.md); the commands below describe earlier work and are not the current launcher.

Source request: `docs/ED2_work_inquries.txt`. Status and next steps are in `PROJECT_SUMMARY.md` and `NEXT_ACTION.md` at repository root.

For the implemented synthetic pilot workflow, run `./run.sh demo`. It validates existing data and avoids rerunning an already completed pilot. `./run.sh --help` lists the supported commands. Real-data and calibration modes are not implemented yet.

For the full 1991 demonstration, run `./run.sh simulate-year` followed by `./run.sh analyse`. This writes separate outputs under `projects/fla/scratch/outputs/catchment-100ha-1991` and reports under `docs/catchment`. The source-backed 1991 flux summary and a diagnostic figure are `ED2_1991_flux_diagnostics.md` and `ED2_1991_diagnostics.png`.

The 72 unique observation columns have definitions, units, ranges and missing-value rules in `projects/fla/data/observation_templates/data_dictionary.csv`. The mode validator uses a `MODE.json` marker and checks CSV headers, source mode, area sums and core physical ranges. For a future real-data folder, `python3 projects/fla/scripts/validate_observation_mode.py init --mode real` creates blank files; `validate --mode real` checks populated data. It does not yet convert real observations into ED2 initial conditions.

Reproduce the read-only HDF5 audit:

```bash
python3 projects/fla/scripts/catchment_audit.py
```

Generate the synthetic 100 ha demonstration only in a clean destination; the generator refuses to overwrite existing files:

```bash
python3 projects/fla/scripts/prepare_catchment_demo.py
python3 projects/fla/scripts/generate_synthetic_timeseries.py
python3 projects/fla/scripts/validate_catchment_data.py
python3 scripts/inputs/build_ed2_inputs_from_staged.py build projects/fla/data/synthetic/catchment_100ha/staging projects/fla/scratch/inputs/catchment_100ha --region-name demo100 --absolute-paths
python3 projects/fla/scripts/make_catchment_config.py
ED2_THREADS=2 projects/fla/scripts/run_ed2.sh ED2IN-fla-catchment-100ha-pilot
ED2_THREADS=2 projects/fla/scripts/run_ed2.sh ED2IN-fla-catchment-100ha-nofusion
```

All catchment records created by the generator carry `data_mode=synthetic`. Blank CSV headers for eleven observation groups are in `projects/fla/data/observation_templates`. The pilot uses 1991 weather from the existing local meteorological driver. Real data must be separately validated and historically consistent with the simulation start before use. The current generator and validator support the synthetic mode only.

## Inventory conversion and 1991 checks

Run the following from the repository root. Supply a fresh destination for each native build.

```bash
python3 projects/fla/scripts/inventory_to_native.py projects/fla/data/synthetic/catchment_100ha/observations projects/fla/data/synthetic/catchment_100ha/staging projects/fla/scratch/inputs/inventory-review --mode synthetic --year 1991
python3 projects/fla/scripts/check_annual_stocks.py
python3 projects/fla/scripts/check_forcing_cycle.py
```

For real or external observations, provide the corresponding mode and observation folder, plus a matching assumptions folder containing MODE.json, stand_mapping.csv and the native staging site and patch tables. These tables supply soil, disturbance class and initial pool assumptions. The converter reads area and age from the stands and cohorts from the inventory. It pools plots by surveyed area within each stand, appropriate for plots with equal sampling probability. Unequal selection probabilities require survey weights before conversion. Inventory and stand years must match the requested initialization year. The demonstrated mapping is one site and one patch per stand.

## 1991 recruitment and storage

All four patches have disturbance type 2. ED2 treats these as plantations and permits the configured plantation stocking PFT (8) to recruit. See ed_params.f90:180 and reproduction.f90:248, 345 and 1074. Each month-end daily file has a PFT 8 seedling at 0.1983 cm DBH in each patch. January also has two nearly identical 29.85 cm cohorts with half the former density in patch one, consistent with the split at fuse_fiss_utils.f90:1758. Together 48 recruits and one split explain the observed net increase of 49. Individual seed origins are unresolved. With fusion disabled the number of cohort records tripled within a year. Measure peak memory before scaling and choose disturbance type from stand history.

The area-weighted restart stocks change by −0.180168 kg C/m² and +245.8225 mm between January 1991 and January 1992. The carbon calculation uses ED2's 365.2425-day conversion for annualized NEP. For the stock comparison, atmospheric exchange is the boundary flux because the carbon stock includes canopy CO₂. Integrating that exchange gives −0.180725 kg C/m². See [the budget equations](../../ED/src/utils/budget_utils.f90#L885) and [the annualization constant](../../ED/src/memory/consts_coms.F90#L427).

The reconstructed external seed input is +0.000781 kg C/m². It uses the PFT 8 seed density and minimum recruit mass in the saved parameter XML, the IALLOM=2 density relation, and one monthly seed input to each of the four plantation patches. These patch inputs are area weighted to the polygon. After seed input, the carbon difference is −0.000223 kg C/m². The water difference after precipitation, vapor exchange, drainage and runoff is +0.2584 mm. See [the stock and flux table](1991_stock_flux_check.csv), [the seed input calculation](../../ED/src/dynamics/reproduction.f90#L1074), and [the recruit mass relation](../../ED/src/init/ed_params.f90#L8190).

The original annual output does not separate the contributions from canopy density, canopy depth, water capacity and phenology. The separate detailed run below records these adjustments at each integration step. ED2 resets its vegetation adjustment terms after budget evaluation, so restart values provide snapshots. The original detailed text output in the example namelist was intended for single-site runs. See [the reset logic](../../ED/src/utils/budget_utils.f90#L1042) and [the detailed-output settings](../../projects/fla/config/ED2IN-fla-catchment-100ha-1991#L1570).

## Four-site budget trace

The scratch run at `projects/fla/scratch/outputs/catchment-100ha-budget-1991` uses local ED2 source built with GNU Fortran 15.2 and serial HDF5. It uses the original annual synthetic namelist with `IDETAILED=1` and one OpenMP thread. In this mode ED2 writes a single table with site and patch identifiers and per-step carbon and water amounts. Single-site detailed output retains its existing format. See [the trace writer](../../ED/src/utils/budget_utils.f90#L903).

The analysis verified 210,240 records at 600-second intervals across four sites. The area-weighted sum of storage changes agrees with the restart snapshots within 5 × 10⁻¹³ kg C/m² and 1.1 × 10⁻⁹ mm. The residual after accounting for the recorded flux and adjustment terms is **−1.73 × 10⁻⁶ kg C/m²** for carbon and **+0.375 mm** for water. The water residual equals about 0.056% of annual precipitation. The trace records approximately −0.242 mm from changes to plant water capacity and +0.114 mm from vegetation resolvability changes. Their inclusion leaves a measurable water residual whose cause is unresolved. Site 1 contributes +0.294 mm after area weighting, about 79% of the polygon residual. The largest absolute individual site-step residual is 0.000625 mm. These diagnostics identify the site to examine before changing integration precision or budget tolerances. See [the signed annual terms](1991_detailed_budget.csv).

The trace captured 11 net seed inputs for +0.000716 kg C/m². The 1992-01-01 restart contains a pending PFT 8 seed adjustment equal to one more monthly input. ED2 consumes it at the next integration step. The earlier estimate multiplied the external seed rate by 12, whereas the trace records contributions passed into the budget during the 1991 integration window. The trace also shows internal seed transfers between patches. See [the reproduction routine](../../ED/src/dynamics/reproduction.f90#L1286) and [the budget adjustment reset](../../ED/src/utils/budget_utils.f90#L1073).

Use the locally built executable and a fresh run name for a replay.

```bash
./run.sh initialise
projects/fla/scripts/run_catchment_budget.sh /path/to/ed_2.2-opt catchment-100ha-budget-replay
python3 projects/fla/scripts/summarize_budget_trace.py
```

The summarizer reads `catchment-100ha-budget-1991` by default. The native input build and namelist use the existing FLA forcing. The serial GNU build used `MAKEFLAGS=-j8 ./install.sh -k E -g -p gnu` in a scratch copy of `ED/build`, with the GNU include file pointed to the system serial HDF5 headers and libraries. For GNU Fortran 15 the scratch include used `-fallow-argument-mismatch` in place of `-fno-whole-file`. The source and outputs are local to the Linux VM.
