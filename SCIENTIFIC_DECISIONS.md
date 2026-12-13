# Scientific decisions

## 2026-12-13: Preserve the existing single-PFT 4×4 demonstration

The 4×4 output proves multiple cohorts but only PFT 8. `ED/src/init/ed_params.f90` describes PFT 8 as late conifers using black spruce reference parameters. It is not justified to relabel these simulated cohorts as measured Swedish spruce or pine. A separate multi-PFT demonstration is required. Existing results remain useful for testing ED2 mechanics.

## 2026-12-13: Do not transfer the 2521 state silently

The 2521 restart belongs to a different spinup configuration. A full `HISTORY` restart requires compatible geometry and state settings. Any partial state transfer must document what is retained and reset. The current 1991 4×4 example reads synthetic `.sss/.pss/.css` files instead.

## 2026-12-13: Separate evidence classes

Existing model meteorology and output are real files, but synthetic initial conditions are illustrations. No actual catchment inventory, eddy flux, stream discharge or boundary is currently available to this project. Simulation success does not imply scientific validation.
