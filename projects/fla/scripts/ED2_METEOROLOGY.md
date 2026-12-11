# ED2 point meteorology

Run the shell launcher from `~/ED2/ecmwf_tools` with Python 3.10 or
later available. Setup creates an isolated Python environment at
`~/ED2/.venv-met`. Use `ED2_MET_VENV` to choose another location and
`ED2_MET_PYTHON` to choose the Python interpreter used during setup. For
downloads, configure your CDS credentials and accept the terms for the selected
dataset in the Copernicus Climate Data Store.

```bash
cd ~/ED2/ecmwf_tools
./ed2_met_download.sh --setup
./ed2_met_download.sh \
  --start-month 2011-01 --end-month 2011-01 \
  --reference-height 150
```

The launcher generates a raw-cache folder from product, selected ERA5 grid
cell, and date range. It generates a separate HDF5 output folder from the
product, requested site coordinates, and date range. Points that select the
same ERA5 cell reuse the raw cache. Use `--dataset-name`, `--download-dir`, or
`--output-dir` to override defaults.

The default site is the existing FLA point at 64.09°N, 19.42°E and the default
download source is ERA5-Land ARCO through the CDS time-series API. Select another
site with `--point LAT LON` or switch to standard ERA5-Land with
`--source standard`. The pipeline records both the ED2 point and the nearest
0.1° meteorology cell. ED2's forcing coordinates match the model point. The
hourly values come from the selected ERA5-Land cell.

The example's 150 m comes from the legacy FLA forcing and is useful for
reproducing that setup. ED2 requires the forcing reference height to exceed
the maximum height of every enabled plant functional type. The pipeline
calculates humidity from the ERA5-Land 2 m dew point and surface pressure,
and uses the near-surface temperature, humidity, and winds as proxies at
the chosen reference height. Use above-canopy observations or vertically
processed atmospheric data for an experiment that depends on forcing height.

`--dry-run` shows the requests without credentials, dependencies, or downloads.
Raw NetCDF bundles are stored under `~/ED2/ecmwf_tools/downloads/<dataset-name>/`
by default. They are checked for the eight source variables, the selected grid
point, and the requested UTC hours before reuse. `--cache-dir` remains an alias
for `--download-dir`.
For the existing separate monthly files, add
`--source standard --netcdf-dir /path/to/monthly/files`. That directory
must contain files such as `t2m_2011-01.nc` for all eight variables and cover the
selected grid cell. For offline files from another product, specify their
accumulation convention with `--source`.

The pipeline differences standard ERA5-Land daily forecast accumulations and
uses ARCO's hourly amounts directly. It shifts hour-ending fluxes to the
start of their UTC interval, averages instantaneous values to the midpoint,
calculates specific humidity, and partitions shortwave radiation into the four
ED2 components. Both wind components are retained. Partial-year requests get
two lookahead months for ED2 interpolation. For complete January-to-December
cycles, output ends at the requested December and reads only the next January's
first hour as the final interval boundary; it does not create next-year HDF5
files.

Each run writes to a new directory containing:

- `ED_MET_YYYYMON.h5` and `ED_MET_DRIVER_HEADER`
- `met_summary.png`, monthly summaries read back from the generated HDF5 files
- `ed2_met_namelist.txt` with the meteorology and point settings to copy into
  the intended point namelist
- `monthly_qc.csv` with sums, sample counts, and the number of small negative
  forcing values set to zero
- `metadata.json` with the source, coordinates, interval convention, input
  filenames, dates, and reference height

The header paths are relative to `projects/fla/config` by default. Keep the
same project layout when copying the forcing to HPC2N. If the namelist is run
from a different directory, pass `--run-dir` to generate the appropriate paths.
Set the simulation dates separately in the namelist and keep them within the
intended forcing period. Configure soil, vegetation, and any restart files
through the existing ED2 namelist and project inputs.
