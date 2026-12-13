# 1991 synthetic catchment ED2 diagnostics

Run: `projects/fla/scratch/outputs/catchment-100ha-1991`; 12 monthly files and 365 daily files.
Cohorts: 24 on 1991-01-01; 73 on 1991-12-31. Sites and patches remain four in monthly files. The daily cohort CSV shows that the increase is in PFT 8 while PFT 6 and 9 cohort counts stay at 6 and 9 respectively. This should be traced to ED2 recruitment and cohort splitting before a longer no-fusion run.

## Polygon carbon fluxes

Monthly GPP, NPP, plant respiration, heterotrophic respiration and NEP are annualized rates in kg C m-2 yr-1 in the installed source (`ED/src/memory/ed_state_vars.F90`, polygon fast and monthly means). Each monthly mean was multiplied by month days / 365.2425, the ED2 year length.

- GPP: 0.540417 kg C m-2 over 1991
- NPP: 0.323156 kg C m-2 over 1991
- PLRESP: 0.217261 kg C m-2 over 1991
- RH: 0.504035 kg C m-2 over 1991
- NEP: -0.180879 kg C m-2 over 1991
- Largest monthly arithmetic residual for NEP = GPP − plant respiration − heterotrophic respiration: 3.04e-08 kg C m-2 month-1.

This checks one reported flux identity; it is not a full ecosystem carbon stock closure. Fire, disturbance, dissolved carbon, changes in storage, and restart state compatibility remain unassessed.

## Polygon water fluxes

Monthly precipitation, canopy-atmosphere vapor exchange, runoff and drainage are signed kg m-2 s-1 rates in the installed source. Integrated values below are mm water equivalent. Negative vapor exchange and drainage retain ED2's source signs; no routing or full water balance is inferred.

- PCPG: 665.895893 mm (signed) over 1991
- VAPOR_AC: -245.973329 mm (signed) over 1991
- RUNOFF: 175.933115 mm (signed) over 1991
- DRAINAGE: -1.574670 mm (signed) over 1991

The synthetic discharge observations come from an independent bucket model; they are not ED2 routed discharge and should not be used for scientific calibration.

Source-backed dataset mapping: `MMEAN_GPP_PY`, `MMEAN_NPP_PY`, `MMEAN_PLRESP_PY`, `MMEAN_RH_PY`, `MMEAN_NEP_PY`, `MMEAN_PCPG_PY`, `MMEAN_VAPOR_AC_PY`, `MMEAN_RUNOFF_PY`, `MMEAN_DRAINAGE_PY`. `_PY` denotes polygon-level output; `MMEAN_` denotes monthly mean. See the adjacent CSV for monthly integrals.
