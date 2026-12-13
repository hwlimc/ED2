# Flakaliden single-site fertilization and irrigation design

The active namelist is [ED2IN-fla](../../projects/fla/config/ED2IN-fla). Run the one-day initialization check from the repository root.

```bash
ED2_THREADS=1 projects/fla/run.sh ED2IN-fla
```

The mode-8 inputs live in [`config/init`](../../projects/fla/config/init/). The current synthetic design has one Flakaliden site on Podzol soil and 16 patches: four replicates per arm of the 2×2 fertilizer × irrigation factorial. The [patch crosswalk](../../projects/fla/config/init/patch_design.csv) records the assignments. Soil properties and stand structure are placeholders, not measured values. Large meteorological forcing is under `projects/fla/scratch/met/`; ED2 support databases are in `projects/fla/scratch/inputs/`.

| Site | Soil | Control | Fertilization | Irrigation | Fertilization + irrigation |
|---|---|---:|---:|---:|---:|
| Flakaliden | Podzol (placeholder properties) | 4 | 4 | 4 | 4 |
| Total | | 4 | 4 | 4 | 4 |

The one site covers the polygon, and each patch covers 6.25% of the polygon. Every patch starts with five cohorts. Two Scots pine size classes use PFT 6, Norway spruce uses 8, birch uses 9, and the understory uses temperate C3 grass PFT 5 as a ground-cover proxy. The pilot uses the previously verified legacy grass setting. These remain synthetic inputs, and the block IDs do not represent measured plot replication.

The current treatment plan is 65 kg N ha⁻¹ yr⁻¹ applied each June from 1987–2016, with NH₄:NO₃ at 50:50 and P at 10% of N; irrigation is 100 mm every two weeks from April through September over the same treatment years. A single event file currently applies fertilizer and irrigation to every patch, so plot-targeted event handling or separate treatment runs are needed to preserve the factorial. ED2's fertilizer routine ignores the P amount, and its `<thin>` event is a placeholder. The 2008 thinning plan removes 30% of basal area from the smallest trees in two patches and from the largest trees in two patches; the patch assignments and code implementation remain pending.

An earlier Apptainer smoke run completed for the previous two-site version. The current one-site input edits have not been rerun. Available met forcing currently covers 1991–2020, so it does not yet cover the full 1987–2025 observation period.

## When Flakaliden needs spin-up

| Use | Starting state |
|---|---|
| One-day input or execution check | No spin-up is needed. Verify ED2 reads the requested structure and reaches the configured stop date. |
| Short treatment trial with measured starting conditions | Initialize the observed stand and date. Use measured or compatible restart values for root-zone moisture, soil temperature, snow if present, and mineral N. If these are missing, use a pretreatment weather period or a soil-state ensemble and check whether treatment contrasts depend materially on those assumptions. |
| Multi-year forest growth with unknown initial soil conditions | Retain inventory-based stand structure and equilibrate the uncertain soil water and thermal states under representative pretreatment forcing. Assess whether alternative plausible initial states still affect outcomes during the evaluation period. |
| Long-term soil carbon, nitrogen cycling, or steady-state questions | Constrain soil pools with observations where possible. If the results depend on poorly known initial C or N pools, spin up those pools with representative pretreatment climate and stand history, and evaluate convergence before using treatment results. Spin up vegetation demography only when the scientific question calls for reconstructing an unknown stand or approaching a long-term reference state. |

For a controlled Flakaliden treatment simulation, prepare one common pretreatment state and branch the treatments at the chosen date. Repeatedly spinning up the synthetic post-treatment mineral N contrast can change the contrast before the comparison begins. Check convergence at the same point in successive forcing cycles for relevant stocks and fluxes, and require the remaining drift to be small relative to observational error or the treatment effect you want to detect. Two plausible initializations that converge to the same treatment contrast can be more informative than a fixed number of spin-up years. The older FLA histories have a different hierarchy and require explicit compatibility checks before reuse.

## Initial diameter distributions

[The 16-panel figure](../../projects/fla/logs/reports/FLA_initial_patch_sizes.png) and [cohort CSV](../../projects/fla/logs/reports/FLA_initial_patch_sizes.csv) use the first history file. Each woody stem in the figure represents one cohort DBH and its density per hectare of the patch. The four woody cohorts total 660 stems per hectare in each patch. The grass proxy is kept in the CSV and excluded from the woody diameter plot. Identical pretreatment woody distributions are intentional in the synthetic inputs.

To initialize from inventory, group trees within each plot by species or PFT and DBH interval. Write one cohort row in the native `.css` for each occupied group. Set its stem density to the number represented divided by sampled area in square metres. Use the root mean square DBH within the group if you want to preserve basal area as well as stem count. ED2 receives the representative diameter and density. Retain the bin limits in the inventory crosswalk.

```bash
python3 projects/fla/scripts/export_fla_patch_sizes.py
Rscript projects/fla/scripts/plot_fla_patch_sizes.R
```
