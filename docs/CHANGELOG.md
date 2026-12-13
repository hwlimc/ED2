# Changelog

## 2026-12-13

- Reorganized the active Flakaliden setup to one site and 16 patches, renamed the site identifier to `flakaliden`, and flattened meteorological files to `projects/fla/scratch/met/`. The synthetic soil row still needs measured Podzol properties; the previous two-site smoke result does not validate this edit.

- Added `projects/fla/scripts/catchment_audit.py` to inventory existing HDF5 output and annual vegetation structure without modifying the baseline.
- Generated `docs/catchment/ED2_variable_inventory.csv`, `ED2_cohort_diagnostics.csv`, and `ED2_output_structure.md` from existing files.
- Added project plan, checkpoint, status, and scientific summary documents.
- Added `projects/fla/scripts/prepare_catchment_demo.py` and `validate_catchment_data.py`. Generated labelled synthetic observations, 11 blank observation templates and staged ED2.2 site/patch/cohort CSV files.
- Converted the staged CSV files to native ED2.2 initialization files in `projects/fla/scratch/inputs/catchment_100ha`.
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

The 1991 budget calculation now uses ED2’s 365.2425-day year and compares the carbon stock with atmospheric exchange plus reconstructed external seed input. The outstanding differences are −0.000223 kg C/m² and +0.2584 mm water. The saved four-site files lack annual totals for the intermittent canopy and vegetation adjustments. See docs/catchment/1991_stock_flux_check.csv.

The 1991 four-site budget run now captures canopy and vegetation adjustments on each integration step. All 210,240 records passed the coverage and accounting checks. The recorded terms leave −1.73 × 10⁻⁶ kg C/m² carbon and +0.375 mm water residuals. The 1992 restart holds one pending monthly seed adjustment beyond the traced interval. Results and reproduction commands are in docs/catchment/README.md and 1991_detailed_budget.csv.

Set the Linux laptop checkout as the active workspace for Mac remote access and added a portable HPC bundle. The first local relocation test identified missing thermal sums, and the corrected bundle passed checksums and wrote the 1991-01-02 restart with four sites, four patches and 24 cohorts using local GNU ED2. The launcher rejects missing completion markers. Slurm and packaged SIF execution on HPC remain unverified. See docs/MAC_LINUX_HPC.md.

Documented separate working layouts for projects that reuse an ED2 runtime and projects that modify Fortran. FLA HPC staging records the image checksum and an optional user-supplied build revision. Default and explicit-image staging passed checksum and metadata checks using the existing SIF. See docs/MULTI_PROJECT_ED2.md.

Removed the superseded smoke bundle and linked two byte-identical replay files and three ED2 fixtures to their canonical copies, deduplicating about 133 MiB. Distinct HDF5 outputs and native inputs remain available. Consolidated the migration instructions and added scoped scratch transfers. Replay and bundle checksums passed, offline scoped sync checks passed, and ./run.sh demo passed.

Added the Ros mode-8 synthetic case and verified its one-day Apptainer run. Both endpoint histories contain 1 polygon, 2 sites, 4 patches and 20 cohorts with the specified PFT composition. Documented treatment assumptions, the legacy-grass workaround for incorrect final restart PFTs in the daily-grass test, and when spin-up is needed. See docs/catchment/ROS_SETUP.md.

Replaced the active ED2IN-fla with the synthetic 2×2 fertilization and irrigation case. Two blocks per soil give 4 patches per treatment, 16 total and 80 initial cohorts. Both HDF5 endpoints passed after running the final filename. Treatment events are pending plot-specific execution and prescribed dates and doses. The old FLA baseline namelist is retained by Git history rather than as a second working file.
