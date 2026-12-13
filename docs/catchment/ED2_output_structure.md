# Existing HDF5 output structure

Source directory: `projects/fla/scratch/outputs/spinup-svb-1991-2020/init`

| Type | Files | First | Last |
|---|---:|---|---|
| D | 10958 | analysis-D-1991-01-01-000000-g01.h5 | analysis-D-2020-12-31-000000-g01.h5 |
| E | 360 | analysis-E-1991-01-00-000000-g01.h5 | analysis-E-2020-12-00-000000-g01.h5 |
| Q | 360 | analysis-Q-1991-01-00-000000-g01.h5 | analysis-Q-2020-12-00-000000-g01.h5 |
| S | 61 | history-S-1991-01-01-000000-g01.h5 | history-S-2021-01-01-000000-g01.h5 |
| Y | 31 | analysis-Y-1990-00-00-000000-g01.h5 | analysis-Y-2020-00-00-000000-g01.h5 |

Dataset shapes and sampled values are in `ED2_variable_inventory.csv`. Each output file represents one timestamp and grid index in its filename. Array dimension order and scientific definitions require source-level verification. The inventory statistics describe the first file of each type, not the full temporal range.

`PACO_ID`/`PACO_N` and `SIPA_ID`/`SIPA_N` encode hierarchy offsets and counts; do not aggregate cohort quantities without patch and site area weights.
