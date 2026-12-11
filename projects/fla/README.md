# ED2 Project Runtime

FLA keeps model inputs, meteorology and generated outputs under `scratch/fla/` at
the repository root. The relative links `data/inputs`, `data/met` and `outputs` let existing
namelists use their usual paths. On a new checkout, populate the data store
before running ED2. From the repository root, set `ED2_REMOTE` to a checkout
with the dataset and run `scripts/sync-data.sh pull`. Use
`scripts/sync-data.sh push --dry-run` to preview a transfer back. The sync
command covers the entire repository's `scratch/` tree. Use `scratch/<site>/`
for each site's data and `scratch/shared/` for datasets used by multiple sites.

Store model inputs through `data/inputs/`, including soil maps in `soil/`
and biomass datasets in `biomass/`. The whole directory points to
`scratch/fla/inputs/` and travels with the same sync command.
Use paths relative to `config/` in the namelists.

Expected layout:

```text
config/   ED2 namelists
scripts/  run_ed2.sh and run_ed2_mpi.sh
data/     project-local meteorology and input data
outputs/  analysis/history output for normal runs
runs/     long-run or spinup output groups
```

Typical usage from `config/`:

```bash
../scripts/run_ed2.sh ED2IN-name
../scripts/run_ed2_mpi.sh 4 ED2IN-name
```

Namelist paths should stay relative to `config/`, for example
`../data/met/ED_MET_DRIVER_HEADER`, `../data/inputs/...`, and
`../outputs/...`.
