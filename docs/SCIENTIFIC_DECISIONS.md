# Scientific decisions

## Baseline preservation, 2026-12-13

The existing FLA configuration and outputs are treated as the baseline. The worktree was already dirty. New work must use separate files and output directories. This avoids conflating the user's previous experiments with this request.

## Spatial interpretation

ED2 sites and patches are ecological model fractions, not automatically georeferenced forest stands or connected stream units. A future catchment map must explicitly link real stands and plots to ED2 elements and area weights. Discharge routing requires a separate assessed model or source modification.

## Synthetic data

Synthetic records are only for workflow testing and cannot validate the real catchment. Do not backdate observed post-1991 vegetation to 1991 without reconstruction.

## Provisional boreal PFT mapping, 2026-12-13

The synthetic pilot maps Scots pine to PFT 6, Norway spruce to PFT 8, and birch to PFT 9 based on the broad PFT names in `ED/src/memory/pft_coms.f90`. These are functional proxies rather than species-specific calibrations. Synthetic initial DBH, heights, and densities are illustrative. ED2 allometry may adjust initialized biomass and height.

## Demonstration spatial units, 2026-12-13

One polygon shares the local weather driver. Four site area fractions encode contrasting synthetic stand soils and stand fractions; each site contains one patch. This tests multi-site input, but it does not represent connected catchment runoff. The baseline `MAXSITE=1` was changed only in the isolated pilot configuration.

## Cohort fusion control, 2026-12-13

For this installed ED2 source, `IFUSION=0` selects the old cohort fusion algorithm during initialization; it does not disable fusion. `MAXCOHORT=0` makes `old_fuse_cohorts` return without merging. The first pilot merged two S01 birch size classes; the isolated no-fusion pilot retained all 24. Use `MAXCOHORT=0` when exact inventory class retention is required, then evaluate its computational cost for larger inventories.

## Synthetic flux and hydrology, 2026-12-13

The generated comparison series uses 1991 weather, not ED2 output. NEE is positive to the atmosphere and equals RECO minus GPP. The hydrology is a simple snow, soil and groundwater bucket with initial combined water storage of 100 mm. It enforces hourly and annual water conservation. This mechanism only tests data handling; it does not establish a physically routed catchment or observational validity.
