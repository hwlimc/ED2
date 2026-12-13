# Observation constrained ED2 catchment project

Status: **in progress; research platform incomplete**. Date: 2026-12-13.

## Current Flakaliden setup

The active FLA configuration is a one-polygon, one-site Flakaliden design on Podzol soil with 16 patches: four replicates per arm of a 2×2 fertilization × irrigation factorial. The small mode-8 inputs live in `projects/fla/config/init/`; the large meteorology is under `projects/fla/scratch/met/`, and observations are staged under `projects/fla/scratch/obs/`. The one-site soil row, cohort sizes/densities, and patch states remain synthetic placeholders. The previous two-site smoke output does not validate this changed structure.

The supplied treatment history is annual June fertilization (65 kg N ha⁻¹ yr⁻¹, NH₄:NO₃ = 50:50, P = 10% of N) and irrigation (100 mm every two weeks, April–September) from 1987 through 2016, plus one 2008 thinning that removes 30% of basal area from below in two patches and from above in two. The local FLA executable applies fertilizer N to named F and FI patches. Irrigation is disabled and fertilizer P has no modeled effect. The project executable implements named-patch thinning. The provisional assignment uses blocks 1–2 from below and 3–4 from above in each arm. Existing met forcing covers only 1991–2020, not the full observation span of 1987–2025.

## Verified baseline

- Repository: `master`, commit `2e04dbf2c0ca4494e337e095fc7436e656689e3c`. The worktree already contains extensive unrelated changes and deleted legacy directories.
- Original FLA baseline configuration: `f2ffd989721d7259ad443d9a3bdc56510f9de693:projects/fla/config/ED2IN-fla`. It starts in 1991, ends in 2021, uses `RUNTYPE='INITIAL'`, `IED_INIT_MODE=0`, `IBIGLEAF=0`, `IFUSION=0`, `MAXSITE=1`, `MAXPATCH=20`, `MAXCOHORT=20`, and PFT IDs 6, 8, 9. These are allowed PFTs; actual output contains only PFT 8 in the sampled run.
- Existing meteorology: `projects/fla/scratch/met/ED_MET_YYYYMMM.h5`, 1991–2020 monthly files. Header declares 3600 second variables and location 64.09 N, 19.7 E. The local metadata records a 150 m reference height and ERA5-Land source processing. Temporal continuity and units within files still need detailed QC.
- Existing output: `projects/fla/scratch/outputs/spinup-svb-1991-2020/init`, 11,770 HDF5 files spanning daily, monthly, history, and annual products. The 1991-01-01 daily file has one site, one patch, and one cohort. Annual January 1 snapshots show three cohorts from 1992 onward, all PFT 8, with DBH under 0.44 cm through 2020. Thus the available run begins near bare ground and does not represent an existing mature 1991 forest. This is a structural finding, not yet a full NPP causal analysis.
- Existing synthetic ED2.2 staged examples and native input converter are in `projects/fla/data/synthetic/initial_conditions_1991` and `scripts/inputs/build_ed2_inputs_from_staged.py`.
- A separate synthetic 100 ha catchment now has 4 sites, 4 patches and 24 input cohorts across PFTs 6, 8, 9. Native ED2.2 initialization files were generated from it. A one-day ED2 pilot completed with the existing Apptainer image, producing 4 sites, 4 patches and 23 output cohorts. Source inspection traced this to initialization fusion: `IFUSION=0` selects the older fusion algorithm. A second isolated pilot with `MAXCOHORT=0` retained all 24 input cohorts.

## Work completed to date

Read the request and baseline configuration, inspected local HDF5 and Fortran initialization readers, and generated a sampled dataset inventory, output structure report, and annual cohort diagnostics with `projects/fla/scripts/catchment_audit.py`. Created eleven blank observation CSV headers, a labelled synthetic 100 ha inventory and soils, native ED2.2 inputs, a validator, and isolated pilot namelists. Two one-day pilots ran to completion. Independent weather-driven synthetic hourly fluxes, daily discharge, and a water balance ledger are now generated and validated; see the design note.

An isolated full-year 1991 ED2 run also completed, producing 365 daily files, 24 monthly files, two annual files and three history files. It retains four sites and four patches. Cohorts rose from 24 on January 1 to 73 on December 31, with the increase concentrated in PFT 8. The source-backed polygon flux summary gives GPP 0.541, NPP 0.323, plant respiration 0.217, heterotrophic respiration 0.504 and NEP -0.181 kg C m-2 for 1991. The NEP = GPP - plant respiration - heterotrophic respiration identity closes to monthly rounding precision. This is not a full carbon stock balance. A 72-column observation dictionary, mode-aware validator, daily cohort series, monthly flux series and diagnostic figure were added. The hydrological routing and spin-up assessments identify the remaining model requirements.

## Scientific limitations

No standardized real forest, flux, soil, boundary, discharge, or management observations were supplied. The new synthetic catchment tests the input path but does not validate the actual landscape. ED2 patch/site hierarchy does not establish connected hydrological routing. Most HDF5 variables still lack source-backed definitions and full temporal statistics. Full carbon and water stock closure, calibrated parameters, and restart compatibility remain pending.

## Next action

Investigate monthly PFT 8 cohort proliferation under no-fusion settings, complete model stock-based carbon and water balances, connect validated observations to native inputs, and implement persistent recovery. Review `NEXT_ACTION.md` before resuming.

Archived five earlier regional planning records under projects/fla/reports/regional-checkpoint-2026-12-13 and linked their active paths to the root records. Diagnosed 48 PFT 8 plantation recruits plus one likely split. Compared restart stocks with annual fluxes. Verified all 360 monthly forcing files and 262992 hourly slots. Implemented dated inventory conversion with explicit stand assumptions and matched all 24 native cohort records.

The 1991 budget calculation now uses ED2’s 365.2425-day year and compares the carbon stock with atmospheric exchange plus reconstructed external seed input. The outstanding differences are −0.000223 kg C/m² and +0.2584 mm water. The saved four-site files lack annual totals for the intermittent canopy and vegetation adjustments. See docs/catchment/1991_stock_flux_check.csv.

The 1991 four-site budget run now captures canopy and vegetation adjustments on each integration step. All 210,240 records passed the coverage and accounting checks. The recorded terms leave −1.73 × 10⁻⁶ kg C/m² carbon and +0.375 mm water residuals. The 1992 restart holds one pending monthly seed adjustment beyond the traced interval. Results and reproduction commands are in docs/catchment/README.md and 1991_detailed_budget.csv.

Set the Linux laptop checkout as the active workspace for Mac remote access and added a portable HPC bundle. The first local relocation test identified missing thermal sums, and the corrected bundle passed checksums and wrote the 1991-01-02 restart with four sites, four patches and 24 cohorts using local GNU ED2. The launcher rejects missing completion markers. Slurm and packaged SIF execution on HPC remain unverified. See docs/MAC_LINUX_HPC.md.

Added the Ros mode-8 synthetic case and verified its one-day Apptainer run. Both endpoint histories contain 1 polygon, 2 sites, 4 patches and 20 cohorts with the specified PFT composition. Documented treatment assumptions, the legacy-grass workaround for incorrect final restart PFTs in the daily-grass test, and when spin-up is needed. See docs/catchment/ROS_SETUP.md.

Replaced the active ED2IN-fla with the synthetic 2×2 fertilization and irrigation case. Two blocks per soil give 4 patches per treatment, 16 total and 80 initial cohorts. Both HDF5 endpoints passed after running the final filename. Treatment events are pending plot-specific execution and prescribed dates and doses. The old FLA baseline namelist is retained by Git history rather than as a second working file.
