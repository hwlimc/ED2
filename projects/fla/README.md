# Flakaliden single-site ED2 experiment

This project contains the Flakaliden single-site, four-treatment experiment and uses the shared ED2 runtime from the repository root.

## Layout

- `config/ED2IN-fla` — the active ED2 namelist.
- `config/init/` — small, version-controlled ED2 site, patch, and cohort initialization files plus the treatment crosswalk. `ED2IN-fla` reads the three native files from this directory.
- `scripts/` — FLA run launcher and project-specific helpers.
- `logs/` — version-controlled run logs and compact generated reports.
- `scratch/met/` — large meteorological forcing, kept out of Git and transferable with rsync.
- `scratch/obs/` — observed field data, kept with other project data on scratch; raw observations have not yet been added here.
- `scratch/inputs/` — ED2 support datasets needed to run this case.
- `scratch/outputs/` — generated model output, excluded from Git.

The current namelist represents one polygon, one Flakaliden site on Podzol soil, 16 patches, and five cohorts per patch. It uses one shared meteorological driver. The 16 patches represent four replicates of each fertilizer × irrigation combination. Initial stand and soil values are still synthetic placeholders; in particular, the soil row reuses the former upland placeholder and must be replaced with Flakaliden measurements. OGE2 mask data and CHD/DGD phenology thermal sums are in project scratch; the thermal sums came from ED2's example dataset and need suitability review. Soil databases, soil-state files, prescribed phenology, and event files are not currently configured. The treatment schedule and ED2 event-code limitations are documented in [the experiment notes](../../docs/catchment/ROS_SETUP.md).

From the repository root, run:

```bash
ED2_THREADS=1 projects/fla/run.sh ED2IN-fla
```

The project expects the ED2 executable in the shared runtime image under `containers/`. Keep model source changes in a separate ED2 worktree and record the selected image or executable with each run.
