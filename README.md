# ED2 workspace

This checkout contains the shared ED2 source and runtime tools. Project-specific namelists, inputs, scripts, records, and scratch data live under `projects/<name>/` so projects can be run and transferred independently.

## Projects

- [Flakaliden single-site experiment](projects/fla/README.md) — current ED2IN, version-controlled initial conditions, scoped rsync helper, and project-local scratch layout.

Large meteorological forcing, ED2 support datasets, and model outputs are kept out of Git in each project's `scratch/` directory. Project-specific small inputs, scripts, and documentation stay version-controlled. Shared ED2 source remains under `ED/`; use a separate worktree when modifying it for a project-specific model build.
