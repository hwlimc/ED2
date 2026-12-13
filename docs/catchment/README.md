# Catchment research work

Source request: `docs/ED2_work_inquries.txt`. Status and next steps are in `PROJECT_SUMMARY.md` and `NEXT_ACTION.md` at repository root.

For the implemented synthetic pilot workflow, run `./run.sh demo`. It validates existing data and avoids rerunning an already completed pilot. `./run.sh --help` lists the supported commands. Real-data and calibration modes are not implemented yet.

For the full 1991 demonstration, run `./run.sh simulate-year` followed by `./run.sh analyse`. This writes separate outputs under `scratch/fla/outputs/catchment-100ha-1991` and reports under `docs/catchment`. The source-backed 1991 flux summary and a diagnostic figure are `ED2_1991_flux_diagnostics.md` and `ED2_1991_diagnostics.png`.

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
python3 scripts/inputs/build_ed2_inputs_from_staged.py build projects/fla/data/synthetic/catchment_100ha/staging scratch/fla/inputs/catchment_100ha --region-name demo100 --absolute-paths
python3 projects/fla/scripts/make_catchment_config.py
ED2_THREADS=2 projects/fla/scripts/run_ed2.sh ED2IN-fla-catchment-100ha-pilot
ED2_THREADS=2 projects/fla/scripts/run_ed2.sh ED2IN-fla-catchment-100ha-nofusion
```

All catchment records created by the generator carry `data_mode=synthetic`. Blank CSV headers for eleven observation groups are in `projects/fla/data/observation_templates`. The pilot uses 1991 weather from the existing local meteorological driver. Real data must be separately validated and historically consistent with the simulation start before use. The current generator and validator support the synthetic mode only.

## Inventory conversion and 1991 checks

Run the following from the repository root. Supply a fresh destination for each native build.

```bash
python3 projects/fla/scripts/inventory_to_native.py projects/fla/data/synthetic/catchment_100ha/observations projects/fla/data/synthetic/catchment_100ha/staging scratch/fla/inputs/inventory-review --mode synthetic --year 1991
python3 projects/fla/scripts/check_annual_stocks.py
python3 projects/fla/scripts/check_forcing_cycle.py
```

For real or external observations, provide the corresponding mode and observation folder, plus a matching assumptions folder containing MODE.json, stand_mapping.csv and the native staging site and patch tables. These tables supply soil, disturbance class and initial pool assumptions. The converter reads area and age from the stands and cohorts from the inventory. It pools plots by surveyed area within each stand, appropriate for plots with equal sampling probability. Unequal selection probabilities require survey weights before conversion. Inventory and stand years must match the requested initialization year. The demonstrated mapping is one site and one patch per stand.

## 1991 recruitment and storage

All four patches have disturbance type 2. ED2 treats these as plantations and permits the configured plantation stocking PFT (8) to recruit. See ed_params.f90:180 and reproduction.f90:248, 345 and 1074. Each month-end daily file has a PFT 8 seedling at 0.1983 cm DBH in each patch. January also has two nearly identical 29.85 cm cohorts with half the former density in patch one, consistent with the split at fuse_fiss_utils.f90:1758. Together 48 recruits and one split explain the observed net increase of 49. Individual seed origins are unresolved. With fusion disabled the number of cohort records tripled within a year. Measure peak memory before scaling and choose disturbance type from stand history.

The area-weighted patch budget stores in the January 1991 and January 1992 histories give a carbon change of −0.180168 kg C/m² and a water change of +245.8225 mm. Subtracting integrated NEP and the resolved precipitation, vapor, drainage and runoff terms leaves +0.000831 kg C/m² and +0.2584 mm respectively. See 1991_stock_flux_check.csv. Carbon includes necromass, seed bank, living, structural and stored plant carbon, canopy CO₂ and committed carbon. Water includes active soil layers, surface water and snow, canopy air and resolvable plant water. The source definitions are in budget_utils.f90:1373 and 1910. These residuals still include external seed inputs, canopy adjustments or other omitted terms as applicable. The water sign follows rk4_derivs.f90:709 and budget_utils.f90:897.
