# Mac, Linux, and HPC workflow

Use the Mac as the remote editor and terminal, the Linux laptop as the active ED2 checkout, and HPC for scheduled runs. The current FLA project lives under `projects/fla/`.

## Project layout

- `projects/fla/config/ED2IN-fla` — version-controlled run settings.
- `projects/fla/config/init/` — small, version-controlled site, patch, cohort, and design inputs.
- `projects/fla/scratch/obs/` — field observations and other project data staged outside Git.
- `projects/fla/scripts/` — project launch and processing scripts.
- `projects/fla/logs/` — compact run logs and generated reports retained with the project.
- `projects/fla/scratch/met/`, `scratch/inputs/`, and `scratch/outputs/` — large or generated files, excluded from Git.

The ED2 source and container images are shared from the workspace root. Projects that modify Fortran should use a separate Git worktree and a separately identified build.

## Run FLA on Linux

```bash
cd ~/ED2
ED2_THREADS=1 projects/fla/run.sh ED2IN-fla
```

The container image is selected by the project launcher. Keep the image checksum, source revision, and namelist with the run record.

## Transfer large project data with rsync

Transfer one scope at a time; the helper does not delete destination files.

```bash
projects/fla/sync-data.sh push --scope met --dry-run user@hpc:/path/to/ED2
projects/fla/sync-data.sh push --scope inputs user@hpc:/path/to/ED2
projects/fla/sync-data.sh pull --scope outputs/fla-factorial-smoke user@hpc:/path/to/ED2
```

Replace the example host and ED2 path with your account's actual locations. The remote may point to the ED2 root or directly to `projects/fla`. Use approved HPC storage and scheduler instructions for the target cluster. The HPC run still needs validation with the target system's ED2 runtime before production use.
