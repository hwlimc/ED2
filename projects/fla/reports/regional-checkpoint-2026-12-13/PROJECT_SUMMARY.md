# FLA ED2 project summary

## Objective and status

Build an observation-ready, multi-cohort boreal catchment ED2 workflow. This is **in progress**. Existing FLA scripts and synthetic initial conditions predate this audit; this checkpoint adds measured output inventory and a reproducible status record. No actual catchment forest inventory, flux tower series, discharge series or catchment boundary has been supplied.

## Baseline and existing results

- Repository branch `master`, commit `2e04dbf2`; many uncommitted changes exist, including deleted legacy components. These were preserved.
- ED2 standalone source is `ED/src`; Apptainer images are `containers/ed2-intel.sif` and `containers/ed2-mpi-intel.sif`. Build provenance of these images has not yet been verified.
- ED2 run types supported by this source are `INITIAL` and `HISTORY` (`ED/src/io/ed_opspec.F90`).
- The regional demonstration uses `projects/fla/config/ED2IN-fla-initial-conditions-example`, `RUNTYPE=INITIAL`, `IED_INIT_MODE=8`, one region and a 4×4 polygon grid. Its `.sss/.pss/.css` inputs are generated from `projects/fla/data/synthetic/initial_conditions_1991/`.
- The 2021–2521 continuation uses `RUNTYPE=HISTORY` and stores restart files in `scratch/fla/outputs/spinup-svb-1991-2020/continuation`. It is separate from the 4×4 demonstration.
- `scratch/fla/met` has 360 monthly HDF5 meteorological files for 1991–2020. A sampled file has one spatial met cell, hourly records, latitude 64.09 and longitude 19.70. Thus the current 4×4 polygons share meteorological forcing.
- Existing 4×4 daily output on 1991-01-01 has **16 sites, 16 patches, 64 cohorts and one PFT (ID 8)**. By 1992-01-01 it has 100 cohorts. These are counts read from HDF5, not a claim that the actual catchment has this structure.
- PFT 8 is the source's late conifer class (`ED/src/init/ed_params.f90`), with black spruce reference parameters. It has not been validated as Norway spruce or Scots pine.
- On the first output day, `DMEAN_GPP_PY` is zero and `DMEAN_NPP_PY` is slightly negative despite 64 initialized cohorts and nonzero LAI. A full cause analysis needs forcing, seasonal physiology and averaging checks.

## New reproducible artifacts

- `scripts/audit_outputs.py` records HDF5 dataset metadata and selected annual cohort diagnostics.
- `reports/ED2_variable_inventory.csv` inventories all 309 datasets in the first 4×4 daily file. Definitions and units are deliberately marked for Fortran verification where absent from HDF5 metadata.
- `reports/ED2_cohort_diagnostics.csv` samples initial and annual 4×4 output. This is a sample, not a complete temporal census.
- `reports/ED2_simulation_audit.md` and `reports/ED2_output_structure.md` describe measured configuration and output hierarchy.

## Scientific decisions and limitations

Use the existing project structure instead of duplicating ED2 source or 360 meteorological files. Synthetic initial conditions are separate from real observations. The existing regional example is multi-cohort but single-PFT, so it does not yet satisfy the requested three-species demonstration. The 500-year spinup cannot automatically initialize the separate 4×4 run; matching geometry and deliberate transfer are required. No calibration or real-catchment scientific validation has been completed.

## Reproduce the measured audit

From repository root:

```bash
python3 projects/fla/scripts/audit_outputs.py scratch/fla/outputs/initial-conditions-region-4x4 projects/fla/reports
python3 projects/fla/scripts/check_regional_4x4_example.py
```

See `NEXT_ACTION.md` for the next implementation step.
