# ED2 output structure — measured 4×4 example

Source file: `scratch/fla/outputs/initial-conditions-region-4x4/analysis-D-1991-01-01-000000-g01.h5`.

The file contains 309 top-level datasets. `DBH`, `PFT`, `NPLANT`, and `LAI_CO` each have 64 cohort records. `PACO_ID` and `PACO_N` each have 16 patch records and specify one-based cohort start and count for each patch. `SIPA_ID` and `SIPA_N` each have 16 site records and specify one-based patch start and count for each site. `PYSI_ID` and `PYSI_N` map polygon records to sites. The first file has 16 sites, 16 patches and 64 cohorts according to the global count datasets.

`DMEAN_GPP_PY` and `DMEAN_NPP_PY` have 16 polygon records. `LAI_PY` has shape `(16, 11, 17)`, so its extra dimensions require source-level interpretation before aggregation. The first file has zero `DMEAN_GPP_PY` but nonzero `LAI_CO`; zero GPP therefore does not imply zero cohorts. The `ED2_variable_inventory.csv` file records all dataset shapes, types and sample ranges. Many output datasets lack self-contained definitions or units; these remain explicitly unverified pending Fortran-source tracing.
