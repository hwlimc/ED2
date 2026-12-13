# Editable 1991 initial-condition example

These are **synthetic demonstration rows**, not observations from the 500 plots and not a validated 1991 catchment state. They provide numeric cells to revise. The single site and patch do not represent the 68 km2 catchment.

`domain.csv` uses the 1991 start from the project inquiry and the 64.09 N, 19.70 E point in the existing SVB meteorology header. `soil_constants.csv` copies the current FLA namelist soil assumptions. Some matching values appear in `ed22_sites.csv`; its remaining terrain fields are illustrative. All patch carbon and nitrogen stocks, stand age, and cohort sizes and densities are illustrative. PFT 8 matches the current FLA namelist, but species mapping must be checked before using real inventory data.

Edit `ed22_sites.csv` for each site or soil unit, `ed22_patches.csv` for each patch, and `ed22_cohorts.csv` for each species/size class. Keep `sname` and `pname` consistent across files. Site areas and patch areas within each site must each sum to 1. Carbon and nitrogen pools in the patch file are in kg/m2; cohort DBH is cm, height is m, and `nplant` is plants/m2. `slsoc` is a soil carbon mass fraction, not a carbon stock. Replace the illustrative pools with values estimated from measurements or a documented spin-up procedure.

The CSV-to-ED2 builder can convert these files into `.sss`, `.pss`, and `.css` text files. `projects/fla/config/ED2IN-fla-initial-conditions-point-example` runs the original one-day point pilot against the existing SVB meteorology. `ED2IN-fla-initial-conditions-example` is now the separate synthetic 4x4 regional pilot. Neither merges measured vegetation with the 2521 restart. Extend the run period only after replacing synthetic rows and checking initialization diagnostics.

From the repository root, rebuild the ED2 text files **after every CSV edit**, then run the pilot:

```bash
python3 scripts/build_ed2_inputs_from_staged.py build \
  projects/fla/data/synthetic/initial_conditions_1991 \
  scratch/fla/inputs/initial_conditions_1991/example \
  --region-name fla_1991_example --ed-run-dir projects/fla/config
ED2_THREADS=1 projects/fla/scripts/run_ed2.sh ED2IN-fla-initial-conditions-point-example
```

The generated inputs are under `scratch/fla/inputs/initial_conditions_1991/example/inits/`, and outputs are under `scratch/fla/outputs/initial-conditions-example/`. Both are outside Git. The one-day pilot completed on 2026-12-12 with one polygon, one site, one patch, two input cohorts, and a 1991-01-02 history file. A successful pilot checks file parsing and execution; it does not validate the illustrative ecology.

The regional pilot has its own files in `regional_4x4/`. The `point_locations.csv` file records an earlier unfilled 12-point idea and is not used by either pilot.
