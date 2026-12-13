# ED2 catchment project instructions

Read `PROJECT_SUMMARY.md`, `MASTER_PLAN.md`, `TASK_STATUS.json`, `CHECKPOINT.md`, and `NEXT_ACTION.md` before changing files. The full request is `docs/ED2_work_inquries.txt`.

Work within `/home/hlim/ED2`. Existing Git changes predate this research task; preserve them, especially deleted legacy trees and modified FLA scripts. Do not reset or clean the worktree. Keep meteorology and model outputs in their current scratch locations; do not copy large data into Git.

Validate model claims against local Fortran source and HDF5 output. Document units and spatial weighting. Use `NPLANT` as trees per m2 only where confirmed by source. Conserve carbon and water in new code and tests. Label all synthetic data explicitly; never present it as actual catchment observations. Prefer short pilot runs before long simulations. Record executed tests and failures in the checkpoint. Update `TASK_STATUS.json` atomically after meaningful progress.
