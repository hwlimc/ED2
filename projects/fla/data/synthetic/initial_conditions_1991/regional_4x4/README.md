# Synthetic 4x4 regional initialization pilot

This is a **technical example**, not a delineation of the real catchment or an observed forest. The coordinates, patch carbon pools, and tree cohorts are illustrative. The 16 cells form one ED2 region, with four rows and four columns. The ED2IN is `projects/fla/config/ED2IN-fla-initial-conditions-example`; it runs from 1991-01-01 to 1991-01-02. The tested one-point configuration remains in `ED2IN-fla-initial-conditions-point-example`.

Read `INPUT_DICTIONARY.md` before editing the CSVs. It explains every column, units, and which supplied values ED2 ignores or recalculates. `INPUT_DIAGNOSTICS.md` compares the current CSV values with the initial model restart and states what this short run can and cannot establish.

The editable inputs are:

- `cells.csv`: the polygon centers and stable cell identifiers.
- `ed22_sites.csv`: one site per polygon, with arbitrary soil and terrain values.
- `ed22_patches.csv`: one patch per polygon, with arbitrary age and carbon-pool values.
- `ed22_cohorts.csv`: two cohorts per polygon, with arbitrary tree sizes and densities.

The 16 cells now have **different illustrative numbers** so each row is easy to revise independently. These differences are invented and do not represent measured spatial variation. Keep `cell_id`, `sname`, and `pname` links consistent. Site area fractions and patch area fractions within each site must each sum to 1. The builder checks these links and area sums. Rebuild generated ED2 inputs after changing a CSV:

```bash
python3 projects/fla/scripts/build_regional_4x4_example.py
ED2_THREADS=1 projects/fla/scripts/run_ed2.sh ED2IN-fla-initial-conditions-example
python3 projects/fla/scripts/check_regional_4x4_example.py
```

The builder creates 48 ED2 text files under `scratch/fla/inputs/initial_conditions_1991/regional_4x4/inits/`: one `.sss`, `.pss`, and `.css` per polygon. It preserves edits to existing CSVs. The ED2IN's `SFILIN` points to their common prefix, and ED2 selects the nearest set for each polygon. Simulation outputs go to `scratch/fla/outputs/initial-conditions-region-4x4/`.

**Regional-input limits in the current pilot:**

- All polygons use the one-cell SVB meteorology at 64.09 N, 19.70 E. Their weather is therefore effectively shared. Spatial weather variation requires a gridded driver.
- `ISOILFLG=2` applies one prescribed soil setup across the region. In this ED2 version, mode 8's direct per-site soil-property override is restricted to a single-polygon run. The `.sss` files still provide site/patch/cohort hierarchy, but changing `sand`, `clay`, `slsoc`, pH, CEC, or bulk density there will **not reliably set distinct regional soil physics**. A tested spatial soil database or code work is required before interpreting regional soil differences.
- The rectangular latitude/longitude grid and 16 synthetic centers are for demonstration. The real catchment needs verified boundary, area weights, plot-to-polygon mapping, and inventory-derived states.

The one-day pilot completed on 2026-12-12 after the different values were added. Its final restart file reports 16 polygons, 16 sites, and 16 patches; initialization diagnostics show different stem density, LAI, and aboveground biomass across polygons. This verifies the input and run wiring, not ecological validity.
