# ED2 meteorology tools

`ed2_met_download.sh` prepares hourly weather for an ED2 point run. It
downloads ERA5-Land or reads monthly NetCDF files already on disk, then writes
the HDF5 meteorology files and driver header that ED2 reads.

The three Python implementation files live in `src/`:
`prepare_ed2_inputs.py` coordinates processing, `download_ed2_meteorology.py`
retrieves or reads ERA5-Land data, and `csv_to_ed2_met.py` writes ED2 HDF5
files and the driver header. Run `ed2_met_download.sh` from this directory;
it calls these Python files automatically. `src` means source code.

The relative links `downloads/` and `outputs/` store the raw weather cache
and generated forcing under `scratch/shared/ecmwf/` in the repository.
From the repository root, pull the meteorology cache with
`./sync-data.sh pull --scope shared/ecmwf user@linux-host:/path/to/ED2`,
or create empty storage with `mkdir -p scratch/shared/ecmwf/{downloads,outputs}` in Bash.

## Setup

```sh
cd ~/ED2/ecmwf_tools
./ed2_met_download.sh --help
./ed2_met_download.sh --setup
```

Setup automatically selects the first installed Python 3.10 or later and
installs the required packages into `~/ED2/.venv-met`. Usually, setup is just
one command. If you want to choose a specific Python, set `ED2_MET_PYTHON`, for
example `ED2_MET_PYTHON=/opt/homebrew/bin/python3 ./ed2_met_download.sh --setup`.
Run setup again once to add Matplotlib to an environment created before the
diagnostic plot was added.
For online downloads, configure your CDS credentials and accept the terms for
the [ERA5-Land time-series dataset](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-land-timeseries?tab=download).

## Preview and download January 2011 for FLA

```sh
./ed2_met_download.sh \
  --start-month 2011-01 --end-month 2011-01 \
  --reference-height 150 \
  --dry-run
```

Remove `--dry-run` to download and prepare the forcing. The raw cache folder is
based on the ERA5 grid cell, product, and date range. For this example, it is
`~/ED2/ecmwf_tools/downloads/era5land-arco-grid-64.1N-019.4E-2011-01_2011-01/`.
The HDF5 output folder is named for the requested site and date range under
`~/ED2/ecmwf_tools/outputs/`, for example
`outputs/era5land-arco-64.09N-019.42E-2011-01_2011-01/`. Nearby points that map to the same ERA5 cell
reuse the same raw downloads, while getting separate ED2 output folders. The
launcher defaults to ERA5-Land ARCO and the FLA point at 64.09°N, 19.42°E. Use `--point LAT LON` for another location or
`--source standard` for standard hourly ERA5-Land. Pass `--download-dir` or
`--output-dir` to choose custom locations; `--cache-dir` is also accepted as
an alias for `--download-dir`.

The 150 m example reproduces the legacy FLA forcing reference height. Choose an
above-canopy height appropriate to your experiment. The reference height must
exceed the maximum height of the plant types enabled in ED2. The pipeline
calculates humidity from the 2 m dew point and surface pressure.

## Convert the existing Svartberget downloads offline

```sh
./ed2_met_download.sh \
  --start-month 2011-01 --end-month 2011-01 \
  --point 64.09 19.70 --reference-height 150 \
  --source standard --netcdf-dir ./svartberget/downloads/svb_met \
  --output-dir ../projects/fla/scratch/met/svartberget-standard-2011-01
```

This example selects a point inside the Svartberget download grid. The
converter requires eight monthly NetCDF files per month with names such as
`t2m_2011-01.nc`. Partial-year requests include two ED2 lookahead months and
need the first hour after them. For a full January-to-December annual cycle,
output stops at the requested December; the next January's first hour is read
only to calculate December's final hourly interval. No next-year HDF5 file is
created.

## Run ED2 with the new files

The output directory contains monthly `ED_MET_YYYYMON.h5` files,
`ED_MET_DRIVER_HEADER`, `ed2_met_namelist.txt`, `monthly_qc.csv`,
`met_summary.png` (monthly temperature, precipitation, radiation, humidity,
and wind summaries), and `metadata.json`. Each HDF5 month is read back and
checked for expected variables, dimensions, coordinates, and finite values.
Long runs are processed one month at a time; the plot contains one summary per
month rather than all hourly records.
Check the QC report and plot, then apply the settings in
`ed2_met_namelist.txt` to a copy of your ED2 point namelist. Make sure the
simulation dates fall in the requested period and give the run its own
analysis and restart output paths.

For example, after preparing the FLA ARCO inputs and starting Docker Desktop:

```sh
cd ~/ED2/projects/fla
cp config/ED2IN-fla.smoke config/ED2IN-fla.arco-test
cat ../../ecmwf_tools/outputs/era5land-arco-64.09N-019.42E-2011-01_2011-01/ed2_met_namelist.txt
```

Edit `config/ED2IN-fla.arco-test` using the printed settings. Then run:

```sh
ED2_DOCKER_IMAGE=edmodel/ed2:gnu-local scripts/run_ed2.sh ED2IN-fla.arco-test
```

For HPC2N, preserve the project layout when transferring the namelist and
processed forcing. The [pipeline guide](../projects/fla/scripts/ED2_METEOROLOGY.md)
covers processing details and path options. Offline conversion and a Mac ED2
smoke test have been verified. Live ARCO retrieval still needs verification.
