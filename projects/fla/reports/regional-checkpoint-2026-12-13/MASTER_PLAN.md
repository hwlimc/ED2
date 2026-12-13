# FLA catchment ED2 plan

Source specification: [`../../docs/ED2_work_inquries.txt`](../../docs/ED2_work_inquries.txt). This plan applies to the existing `projects/fla` project and `scratch/fla` data store. Keep large files in `scratch/`; use Git for code and small metadata.

## Dependency order

1. Audit repository, meteorology, existing ED2 outputs, model structure and baseline configuration (tasks 2–5, 12).
2. Define catchment mapping and observation schemas; validate synthetic examples (tasks 6–11).
3. Validate inventory-to-ED2 initialization and short pilots before changing PFTs or allometry (tasks 13–14, 20).
4. Verify parameter and output definitions in Fortran; build flux, hydrology and calibration tools (tasks 3–4, 15–18).
5. Document branch-pool design without changing model carbon accounting (task 19).
6. Add robust execution and recovery after individual stages work (tasks 21–25).

## Acceptance rule

A task is complete only with an executable result, verified output and documented limitations. Synthetic observations test workflow mechanics; they do not validate the actual catchment. Never silently reinterpret PFT 8 as Norway spruce or Scots pine. Preserve the existing baseline and never overwrite its outputs.

See `TASK_STATUS.json`, `PROJECT_SUMMARY.md`, and `NEXT_ACTION.md` for current state.
