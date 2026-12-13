# Guide to the 4×4 example inputs

These CSVs contain **invented demonstration values**. They are a format and execution example, not measured conditions for the Swedish catchment. ED2 does not read the CSVs directly: `build_regional_4x4_example.py` writes one `.sss`, `.pss`, and `.css` set per polygon. The order of columns in those generated files matters because ED2 reads values by position.

## How one row relates to the next

`cells.csv` identifies a polygon center. Every site, patch, and cohort row has a `cell_id` pointing to it. Within a cell, `sname` links the site to its patches and cohorts; `pname` links a patch to its cohorts. The current example has one site, one patch, and two input cohorts in each polygon. `area=1` means the site or patch represents its whole parent unit; it does **not** mean one hectare.

## `cells.csv` — polygon locations

| Column | Meaning | Unit / note |
| --- | --- | --- |
| `cell_id` | Editable identifier, such as `r1c1` for row 1, column 1 | Must match the other CSVs |
| `latitude`, `longitude` | Center of the regional polygon | Decimal degrees, WGS84; must match ED2IN bounds and grid spacing |

Changing only `cells.csv` does not move the ED2 grid. Change the ED2IN grid definition and the builder's expected centers together, then verify the generated filenames and output coordinates.

## `ed22_sites.csv` — physical sites within polygons

| Column | Meaning | Unit / current behavior |
| --- | --- | --- |
| `cell_id` | Links row to polygon | Builder only; removed from `.sss` |
| `sname` | Site identifier | Must match `sname` in patches and cohorts |
| `area` | Share of polygon occupied by the site | Fraction; site areas per polygon sum to 1 |
| `depth` | Soil depth to bedrock | m; used to select the lowest simulated layer |
| `nscol` | Soil color class | Integer; 21 uses the legacy color method here |
| `ntext` | Soil texture class code | Integer; regional soil behavior needs verification against the soil database and model output |
| `sand`, `clay` | Sand and clay mass fractions | 0–1; their sum must be below 1; **not applied as distinct continuous soil properties across this regional run** |
| `slsoc` | Soil organic carbon concentration | kg C/kg dry soil; **not** the dynamic soil carbon stock; regional per-site override is limited in this source version |
| `slph` | Soil acidity | pH; regional per-site override is limited |
| `slcec` | Cation exchange capacity | mol/kg; regional per-site override is limited |
| `sldbd` | Dry bulk density | kg/m³; regional per-site override is limited |
| `elevation` | Terrain elevation | m; read, but not used for active lateral routing in this example |
| `slope`, `aspect` | Terrain slope and direction | degrees; read, but not used for active lateral routing here |
| `tci` | Topographic convergence index | Dimensionless; read, but catchment routing is not active here |
| `moist_f` | Topographic moisture decay parameter | m⁻¹; not used by the current routing setup |
| `moist_w` | Soil wetness index | Dimensionless; not used by the current routing setup |

The ED2IN currently uses `ISOILFLG=2`, prescribed common sand/clay and soil parameters, and a single initial soil moisture profile (`SLMSTR`). The `.sss` values above are retained as editable records, but their apparent differences should **not** be interpreted as tested differences in soil physics across the polygons. A spatial soil input and a validation run are needed for that.

## `ed22_patches.csv` — stand and dead organic matter state

| Column | Meaning | Unit / current behavior |
| --- | --- | --- |
| `cell_id` | Links row to polygon | Builder only; removed from `.pss` |
| `time` | Year label | Ignored for this mode-8 initialization |
| `sname`, `pname` | Site and patch identifiers | Link patch to site and cohorts |
| `dtype` | Disturbance or land-use category | Integer; **2 means forest plantation** in ED2.2 mode 8, not a generic forest |
| `age` | Time since the patch's disturbance | years; current arbitrary values span 30–69 |
| `area` | Share of the site in this patch | Fraction; patch areas within each site sum to 1 |
| `fgc`, `fsc` | Fast litter carbon above ground / below ground | kg C/m² |
| `stgc`, `stsc` | Structural dead organic carbon above ground / below ground | kg C/m² |
| `stgl`, `stsl` | Lignin in structural material above ground / below ground | kg lignin/m², **not** kg C/m² |
| `msc` | Microbial soil carbon | kg C/m²; combined into `ssc` when `DECOMP_SCHEME` is not 5 |
| `ssc` | Humified slow soil carbon | kg C/m²; current ED2IN uses `DECOMP_SCHEME=2` |
| `psc` | Passive soil carbon | kg C/m²; combined into `ssc` when `DECOMP_SCHEME` is not 5 |
| `fsn` | Fast litter nitrogen above and below ground | kg N/m² |
| `msn` | Mineralized soil nitrogen | kg N/m² |
| `dummy1`–`dummy4` | Required legacy columns | Ignored; zero is appropriate |

`fgc`, `fsc`, `stgc`, `stsc`, `msc`, `ssc`, and `psc` are **model carbon pools**. They cannot be filled merely by copying a measured soil-carbon percentage. A real setup needs measured litter, deadwood, soil stock, and/or a documented spin-up partition.

## `ed22_cohorts.csv` — tree groups within each patch

| Column | Meaning | Unit / current behavior |
| --- | --- | --- |
| `cell_id` | Links row to polygon | Builder only; removed from `.css` |
| `time` | Year label | Ignored for this initialization |
| `sname`, `pname`, `cname` | Site, patch, cohort identifiers | Must link consistently; `cname` unique within patch |
| `dbh` | Stem diameter at breast height | cm; **used** to initialize tree size |
| `height` | Supplied tree height | m; **ignored** in this mode: ED2 calculates height from DBH and PFT allometry |
| `pft` | ED2 plant functional type | Integer; current **8 = late conifer**, parameterized using black spruce in this source version; not an observed species label |
| `nplant` | Stem density inside the patch | plants/m²; multiply by 10,000 for stems/ha |
| `bdead`, `balive` | Supplied structural and living biomass | kg C/plant; ED2 recalculates these from DBH and PFT in this mode |
| `dummy1`, `dummy2` | Required legacy columns | Ignored; zero is appropriate |

The arbitrary `height` values in this CSV do not control the model's tree heights. For real inventory data, compare observed heights against ED2's calculated heights and revise the allometry or PFT choice if needed. The current PFT 8 should not automatically be interpreted as Norway spruce or Scots pine.

## What would show scientific credibility?

After replacing the invented rows, compare initialized stem density, DBH distribution, height, basal area, biomass, LAI, litter, soil carbon, soil moisture, and soil temperature against independent observations. Then check carbon and water balance and multi-year behavior. A successful one-day pilot only verifies file parsing and numerical execution.

Definitions follow this checkout's `ED/src/io/ed_read_ed22_initial.f90`, `ED/src/init/ed_params.f90`, and the [ED2 initial-conditions guide](https://github.com/EDmodel/ED2/wiki/Initial-Conditions). Where general documentation and this checkout differ, the installed source and run output govern this example.
