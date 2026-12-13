# Vegetation and soil spin-up strategy

Status: research design informed by the isolated 1991 synthetic run; no production spin-up completed.

The original FLA configuration starts from `IED_INIT_MODE=0`, with one tiny cohort at the first daily output. It does not represent a mature 1991 forest. The synthetic ED2.2 text initialization uses `IED_INIT_MODE=8`, four sites, four patches and 24 input cohorts, so vegetation can start from an explicit inventory-like state. In the 1991 no-fusion run, polygon GPP is 0.541 kg C m-2, NPP 0.323 kg C m-2, and NEP -0.181 kg C m-2. These are demonstration results only; the negative NEP cannot be used to infer a real catchment carbon balance.

For real observations, start with the actual inventory year and reconstruct 1991 only if the stand history supports it. Keep stand age and management chronology explicit. Initialize vegetation from inventory and ED2 allometry, then compare model DBH, height, density, LAI and biomass against observed values. Do not equate reported dry biomass to carbon without a documented carbon fraction.

Equilibrate soil moisture, temperature and snow over repeated observed weather years or a suitable historical forcing period. Assess soil C and N pools separately; a fixed-duration spin-up is not evidence of convergence. Compare successive cycles' soil carbon, nitrogen, moisture, LAI, GPP, NPP, respiration, runoff and drainage, with flux and stock units kept consistent. Retain the observed vegetation structure during soil equilibration if that is the scientific target; a centuries-long free demographic spin-up may erase known managed-forest history.

History files are only candidates for restart when the source version, geometry, PFT settings, state variables, soil layers and model parameters are compatible. The existing regional 4x4 and one-point FLA histories must not be transferred into the four-site catchment by filename alone. A restart compatibility pilot and state comparison remain required.

For Flakaliden, see the [spin-up decision table](ROS_SETUP.md#when-flakaliden-needs-spin-up) for the distinction between an input check, a dated treatment experiment, and long-term soil equilibrium.
