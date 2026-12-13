# Changelog

## 2026-12-13

- Added `projects/fla/scripts/catchment_audit.py` to inventory existing HDF5 output and annual vegetation structure without modifying the baseline.
- Generated `docs/catchment/ED2_variable_inventory.csv`, `ED2_cohort_diagnostics.csv`, and `ED2_output_structure.md` from existing files.
- Added project plan, checkpoint, status, and scientific summary documents.
- Added `projects/fla/scripts/prepare_catchment_demo.py` and `validate_catchment_data.py`. Generated labelled synthetic observations, 11 blank observation templates and staged ED2.2 site/patch/cohort CSV files.
- Converted the staged CSV files to native ED2.2 initialization files in `scratch/fla/inputs/catchment_100ha`.
- Added a separate one-day pilot namelist through `make_catchment_config.py`; ran ED2 successfully with the existing Apptainer image. Pilot produced 4 sites, 4 patches and 23 cohorts from 24 input cohorts.
- Added audit, design, and reproduction notes in `docs/catchment`.
- Traced initial cohort reduction to `old_fuse_cohorts`; added isolated `MAXCOHORT=0` pilot. The second one-day run retained all 24 cohorts.
- Recorded public ED2, ICOS Svartberget, and Krycklan data candidates without downloading or treating them as catchment observations.
- Added `run.sh` as an idempotent interface for the implemented synthetic pilot steps; `./run.sh demo` completed using the existing pilot outputs.
- Added independent weather-driven synthetic hourly fluxes, daily discharge and soil monitoring, plus daily water balance ledger. Extended the validator to check NEE arithmetic and water balance residuals.
- Ran a separate full-year 1991 ED2 no-fusion experiment. Added monthly polygon flux and daily cohort analysis plus a diagnostic figure.
- Source-checked key carbon and water polygon flux units in local ED2 code and marked them in the HDF5 inventory. Added 72-column observation dictionary and mode-aware validator with source isolation.
- Documented spin-up and hydrological routing constraints. Tested the synthetic validator, mode mismatch rejection and idempotent `./run.sh demo`.

Archived five earlier regional planning records under projects/fla/reports/regional-checkpoint-2026-12-13 and linked their active paths to the root records. Diagnosed 48 PFT 8 plantation recruits plus one likely split. Compared restart stocks with annual fluxes. Verified all 360 monthly forcing files and 262992 hourly slots. Implemented dated inventory conversion with explicit stand assumptions and matched all 24 native cohort records.
