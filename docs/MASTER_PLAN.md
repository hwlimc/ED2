# ED2 catchment research plan

Source specification: [docs/ED2_work_inquries.txt](docs/ED2_work_inquries.txt). Tasks 1–25 and their acceptance criteria remain authoritative. The Linux VM is the development environment; HPC is reserved for validated production runs. The macOS workstation is the user interface.

## Dependency order

1. Preserve and audit the existing model, weather, outputs, and local changes (tasks 1–5).
2. Define catchment geometry, observation schemas, provenance, and synthetic demonstration data (tasks 6–11).
3. Validate native initialization, investigate low NPP, and pilot spin-up (tasks 12–14, 20).
4. Build observation comparison, calibration, hydrology assessment, and branch turnover design (tasks 15–19).
5. Complete interface, documentation, recovery, and acceptance evidence (tasks 21–25).

Each task is tracked in `TASK_STATUS.json`. Completion requires actual executed evidence, not planned code. Missing observations block scientific validation but not demonstration work. Keep synthetic and real data separate. Never overwrite the original baseline or the existing dirty worktree.
