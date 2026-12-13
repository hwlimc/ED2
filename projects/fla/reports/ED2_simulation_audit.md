# ED2 FLA simulation audit — initial pass

## Repository and execution

Repository `master` at `2e04dbf2`. Existing uncommitted changes were preserved. Standalone source is `ED/src`; serial and MPI Apptainer images exist in `containers/`. Their build commit and compiler flags have not been independently recovered. Run scripts are `projects/fla/scripts/run_ed2.sh` and `run_ed2_mpi.sh`.

## Configurations

The 4×4 synthetic regional run is `projects/fla/config/ED2IN-fla-initial-conditions-example`. It uses `RUNTYPE=INITIAL`, `IED_INIT_MODE=8`, one region, `GRID_RES=0.028`, PFT list `8`, and starts 1991-01-01. It ended 1995-01-01 according to the namelist. Its existing output has 1,462 daily analysis files. `IFUSION=0` in this configuration.

The first spinup is `ED2IN-fla-spinup-init`, with `RUNTYPE=INITIAL` and `IED_INIT_MODE=0`, ending 2021-01-01. `ED2IN-fla-spinup-history-2021-2521` uses `RUNTYPE=HISTORY`, reads the first spinup's 2021 restart and writes continuation state through 2521-01-01. The two configurations are distinct from the 4×4 initial-condition run.

## Meteorology

`scratch/fla/met` has 360 `ED_MET_YYYYMON.h5` files covering 1991–2020. A sampled month has hourly data in one 1×1 cell with lat 64.09, lon 19.70 and 150 m forcing reference height. Exact source provenance and any gap filling remain to verify.

## Measured output and limitations

First 4×4 daily HDF5 output: 16 sites, 16 patches, 64 cohorts, all PFT 8, DBH 7.0–26.50 cm. January 1992 output: 100 cohorts. The output is therefore multi-cohort, despite one PFT. First-day zero polygon GPP and slightly negative NPP cannot be attributed to missing vegetation, because cohorts and LAI are present. See `ED2_cohort_diagnostics.csv`.

This is an audit of existing results, not a new successful simulation or real-catchment validation.
