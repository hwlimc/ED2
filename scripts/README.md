# Shared scripts

The working scripts live in purpose-based folders. The files with the same
names directly in `scripts/` are launchers or links kept for existing commands
and documentation.

| Folder | Purpose | Files |
| --- | --- | --- |
| `inputs/` | Build or illustrate ED2 input datasets | `build_ed2_inputs_from_staged.py`, `create_staging_examples.py` |
| `running/` | Build the MPI container and transfer large run data | `build_mpi_sif.sh`, `sync-data.sh` |
| `outputs/` | Extract ED2 HDF5 results to CSV | `extract_ed2_outputs.py`, `export_h5_to_csv.py` |
| `maintenance/` | Source-code inspection utilities | `count_lines.sh`, `diff_version.sh` |

ERA5-Land download and conversion are in `ecmwf_tools/`. FLA run commands,
regional initialization tools, and project-specific checks remain in
`projects/fla/scripts/`. This keeps the code that prepares meteorology separate
from the code that launches a model run.

Use the existing public paths, for example
`python3 scripts/build_ed2_inputs_from_staged.py --help`,
`scripts/build_mpi_sif.sh`, and `scripts/sync-data.sh`. The launcher files
forward to the grouped implementations.

`create_staging_examples.py` uses older dataset paths under `projects/data/`;
those source datasets are not part of the current FLA layout. Review its input
paths before running it. `export_h5_to_csv.py` expands every value in every HDF5
dataset and can produce large exports; use `extract_ed2_outputs.py` for selected
variables.
