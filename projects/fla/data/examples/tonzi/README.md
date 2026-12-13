# Tonzi source records in CSV form

These are comma-separated copies of the bundled EDTS Tonzi example. Run
`python3 projects/fla/scripts/extract_tonzi_example.py` from the repository root
to regenerate them. No values were invented or rescaled.

| File | Source | Contents |
| --- | --- | --- |
| `tonzi_patches.csv` | `EDTS/tonzi/Tonzi_Simple3PFT_20191017.lat38.432lon-120.966.pss` | All 21 patch records, including organic matter pools |
| `tonzi_cohorts.csv` | Matching `.css` | All 51 cohort records |
| `tonzi_soil_pools.csv` | Same `.pss` | Soil/litter pool columns selected from each patch for easier review |

The 21 patch `area` fractions sum to 1 (20 patches at 0.03 and one at 0.40).
Every patch has `age=0`, `trk=2`, `water=0`, and the same pool values:
`fsc=0.714`, `stsc=1.29`, `stsl=3.1`, `ssc=4.71`, `psc=0`, `msn=1`,
`fsn=1`. The cohort table has PFT codes 5, 7, and 11. These are source
values, not estimates of your Swedish catchment.

`fsc` is fast soil litter carbon; `stsc` structural soil carbon; `stsl`
structural soil lignin; `ssc` slow soil carbon; `psc` passive soil carbon;
`msn` mineralized soil nitrogen; and `fsn` fast litter nitrogen. The Tonzi
`.pss` file stores these as model pools within each patch. They do **not**
specify sand/clay fraction, soil depth, pH, bulk density, initial soil water,
or soil temperature. No corresponding Tonzi `.sss` site file or ED2IN with
those physical soil settings is present in this local EDTS directory, so no
physical soil values have been filled in.

These files preserve the original Tonzi column layout. They are **not** the
`ed22_sites.csv`, `ed22_patches.csv`, and `ed22_cohorts.csv` schema used by
`build_regional_4x4_example.py`: that builder needs additional site fields,
links, and ED2.2 columns. In particular, do not rename these CSVs to the
builder's filenames and run them as FLA initial conditions.
