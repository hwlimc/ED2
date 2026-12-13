#!/usr/bin/env python3
"""Prepare and validate hourly ED2 meteorology for a single site."""

from __future__ import annotations

import argparse
import calendar
import csv
from datetime import date, datetime, time, timedelta, timezone
import json
import logging
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from download_ed2_meteorology import (
    ARCO_DATASET, DATASET, DEFAULT_OUTPUT, DEFAULT_POINT, VARIABLES,
    fetch_bundles, grid_coordinate, monthly_windows, read_bundle, read_weather,
)


SOURCE_UNITS = {
    "t2m": {"k"}, "d2m": {"k"}, "sp": {"pa"}, "tp": {"m"},
    "ssrd": {"jm-2", "j/m2"}, "strd": {"jm-2", "j/m2"},
    "u10": {"ms-1", "m/s"}, "v10": {"ms-1", "m/s"},
}
NEGATIVE_TOLERANCE = {"tp": 1e-7, "ssrd": 10.0, "strd": 10.0}
TOOLS_DIR = Path(__file__).resolve().parents[1]
ED2_ROOT = TOOLS_DIR.parent
PROJECT = ED2_ROOT / "projects" / "fla"
PREFIX = "ED_MET_"


def parse_month(value: str) -> date:
    if len(value) != 7:
        raise argparse.ArgumentTypeError("Use YYYY-MM")
    try:
        return date.fromisoformat(value + "-01")
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Use YYYY-MM") from exc


def next_month(month: date) -> date:
    return (month.replace(day=28) + timedelta(days=4)).replace(day=1)


def forcing_window(final: date) -> tuple[date, date]:
    # ED2 may enter the next month at the simulation end and open one more for interpolation.
    last_output_month = next_month(next_month(final))
    return last_output_month, next_month(last_output_month)


def forcing_plan(start: date, final: date) -> tuple[date, date, bool]:
    """Avoid extra HDF5 lookahead months for complete calendar-year cycles."""
    complete_year_cycle = start.month == 1 and final.month == 12
    if complete_year_cycle:
        # Include Jan 1 only as a boundary sample for the final hourly interval.
        return final, next_month(final), True
    last_output_month, boundary = forcing_window(final)
    return last_output_month, boundary, False


def automatic_dataset_name(source: str, point: tuple[float, float], start: date, end: date) -> str:
    latitude, longitude = point
    lat_hemisphere = "N" if latitude >= 0 else "S"
    lon_hemisphere = "E" if longitude >= 0 else "W"
    return (
        f"era5land-{source}-{abs(latitude):05.2f}{lat_hemisphere}-"
        f"{abs(longitude):06.2f}{lon_hemisphere}-{start:%Y-%m}_{end:%Y-%m}"
    )


def automatic_download_name(source: str, grid_point: tuple[float, float], start: date, end: date) -> str:
    latitude, longitude = grid_point
    lat_hemisphere = "N" if latitude >= 0 else "S"
    lon_hemisphere = "E" if longitude >= 0 else "W"
    return (
        f"era5land-{source}-grid-{abs(latitude):04.1f}{lat_hemisphere}-"
        f"{abs(longitude):05.1f}{lon_hemisphere}-{start:%Y-%m}_{end:%Y-%m}"
    )


def inspect_hdf5_month(path: Path, qc: dict, month: date, model_point) -> dict:
    """Read back an ED2 month file, validate its dimensions and summarize its data."""
    import h5py
    import numpy as np

    expected_hours = calendar.monthrange(month.year, month.month)[1] * 24
    with h5py.File(path, "r") as handle:
        required = ("lon", "lat", "hgt", "tmp", "pres", "sh", "ugrd", "vgrd",
                    "prate", "dlwrf", "nbdsf", "nddsf", "vbdsf", "vddsf")
        missing = [name for name in required if name not in handle]
        if missing:
            raise ValueError(f"{path.name}: missing HDF5 datasets {', '.join(missing)}")
        if handle["lon"].shape != (1, 1) or handle["lat"].shape != (1, 1):
            raise ValueError(f"{path.name}: expected a single ED2 grid cell")
        if not np.isclose(handle["lon"][0, 0], model_point[1]) or not np.isclose(handle["lat"][0, 0], model_point[0]):
            raise ValueError(f"{path.name}: HDF5 coordinates do not match the requested ED2 point")
        values = {}
        for name in required[2:]:
            data = handle[name]
            if data.shape != (1, 1, expected_hours):
                raise ValueError(f"{path.name}: {name} has shape {data.shape}; expected (1, 1, {expected_hours})")
            series = data[0, 0, :]
            if not np.isfinite(series).all():
                raise ValueError(f"{path.name}: {name} contains missing or non-finite values")
            values[name] = series

    qc = dict(qc)
    temperature_c = values["tmp"] - 273.15
    wind = np.hypot(values["ugrd"], values["vgrd"])
    shortwave = values["nbdsf"] + values["nddsf"] + values["vbdsf"] + values["vddsf"]
    qc.update({
        "hours": expected_hours,
        "temperature_mean_c": float(temperature_c.mean()),
        "temperature_min_c": float(temperature_c.min()),
        "temperature_max_c": float(temperature_c.max()),
        "specific_humidity_mean_g_kg": float(values["sh"].mean() * 1000),
        "wind_speed_mean_m_s": float(wind.mean()),
        "longwave_mj_m2": float(values["dlwrf"].sum() * 0.0036),
        "shortwave_mj_m2": float(shortwave.sum() * 0.0036),
        "precipitation_mm": float(values["prate"].sum() * 3600),
    })
    if any(np.any(values[name] < 0) for name in ("prate", "dlwrf", "nbdsf", "nddsf", "vbdsf", "vddsf")):
        raise ValueError(f"{path.name}: negative precipitation or radiation in ED2 HDF5 output")
    return qc


def write_diagnostic_plot(summary: list[dict], path: Path) -> None:
    """Write a compact monthly summary plot without retaining hourly data."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt

    dates = [datetime.strptime(row["month"], "%Y-%m") for row in summary]
    fig, axes = plt.subplots(5, 1, figsize=(12, 12), sharex=True)
    axes[0].plot(dates, [row["temperature_mean_c"] for row in summary], color="firebrick", label="Mean")
    axes[0].fill_between(dates, [row["temperature_min_c"] for row in summary],
                         [row["temperature_max_c"] for row in summary], color="salmon", alpha=0.3,
                         label="Monthly min–max")
    axes[0].set_ylabel("Temperature (°C)")
    axes[0].legend(loc="upper right", ncol=2)
    axes[1].bar(dates, [row["precipitation_mm"] for row in summary], width=22, color="steelblue")
    axes[1].set_ylabel("Precipitation (mm/month)")
    axes[2].plot(dates, [row["shortwave_mj_m2"] for row in summary], label="Shortwave", color="darkorange")
    axes[2].plot(dates, [row["longwave_mj_m2"] for row in summary], label="Longwave", color="purple")
    axes[2].set_ylabel("Radiation (MJ/m²/month)")
    axes[2].legend(loc="upper right")
    axes[3].plot(dates, [row["specific_humidity_mean_g_kg"] for row in summary], color="teal")
    axes[3].set_ylabel("Specific humidity (g/kg)")
    axes[4].plot(dates, [row["wind_speed_mean_m_s"] for row in summary], color="slategray")
    axes[4].set_ylabel("Wind speed (m/s)")
    axes[4].set_xlabel("Month (UTC)")
    year_step = max(1, len(summary) // 120)
    axes[4].xaxis.set_major_locator(mdates.YearLocator(base=year_step))
    axes[4].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    for axis in axes:
        axis.grid(True, alpha=0.25)
    fig.suptitle("ED2 meteorology monthly quality overview", y=1.0)
    fig.tight_layout()
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)


def check_units(units: dict[str, str]) -> None:
    for field, notation in units.items():
        normalized = notation.lower().replace(" ", "").replace("*", "").replace("^", "")
        if normalized not in SOURCE_UNITS[field]:
            raise ValueError(f"{field} has unexpected units {notation!r}")


def partition_shortwave(shortwave, pressure, latitude: float, longitude: float, month: date):
    """Port the point forcing's legacy solar geometry and Weiss–Norman split."""
    import numpy as np

    hours = np.arange(len(shortwave))
    angle = 2 * np.pi * (month.timetuple().tm_yday + hours // 24) / 366
    declination = np.deg2rad(0.322003 - 22.971 * np.cos(angle) - 0.357898 * np.cos(2 * angle)
                            - 0.14398 * np.cos(3 * angle) + 3.94638 * np.sin(angle)
                            + 0.019334 * np.sin(2 * angle) + 0.05928 * np.sin(3 * angle))
    equation = (0.000075 + 0.001868 * np.cos(angle) - 0.032077 * np.sin(angle)
                - 0.014615 * np.cos(2 * angle) - 0.040849 * np.sin(2 * angle)) * 86400 / (2 * np.pi)
    sun_lon = 180 - 360 * ((hours % 24 + 0.5) * 3600 + equation) / 86400
    lat = np.deg2rad(latitude)
    cosz = np.sin(lat) * np.sin(declination) + np.cos(lat) * np.cos(declination) * np.cos(np.deg2rad(sun_lon - longitude))
    daytime = cosz > np.cos(np.deg2rad(88))
    visible = 0.52 * shortwave
    infrared = shortwave - visible
    vis_direct = np.zeros(len(shortwave))
    nir_direct = np.zeros(len(shortwave))

    zenith = cosz[daytime]
    optical_mass = pressure[daytime] / (101325.0 * zenith)
    vis_toa, nir_toa = 0.43 * 1353.3, 0.57 * 1353.3
    vis_beam = vis_toa * np.exp(-0.185 * optical_mass) * zenith
    log_secant = np.log10(1.0 / zenith)
    water_absorption = 1353.3 * 10 ** (-1.1950 + 0.4459 * log_secant - 0.0345 * log_secant**2)
    nir_beam = np.maximum(0, (nir_toa * np.exp(-0.060 * optical_mass) - water_absorption) * zenith)
    vis_clear = vis_beam + 0.4 * (vis_toa - vis_beam) * zenith
    nir_clear = nir_beam + 0.6 * (nir_toa - nir_beam - water_absorption) * zenith
    sky_ratio = shortwave[daytime] / (vis_clear + nir_clear)
    visible[daytime] = shortwave[daytime] * vis_clear / (vis_clear + nir_clear)
    infrared[daytime] = shortwave[daytime] - visible[daytime]
    for band, total, beam, clear, limit, offset in (
        (vis_direct, visible, vis_beam, vis_clear, 0.9, 0.7),
        (nir_direct, infrared, nir_beam, nir_clear, 0.88, 0.68),
    ):
        fraction = beam / clear * (1 - ((limit - np.clip(sky_ratio, 0, limit)) / offset) ** 0.667)
        band[daytime] = total[daytime] * np.clip(fraction, 0, 1)

    return {"vbdsf": vis_direct, "vddsf": visible - vis_direct,
            "nbdsf": nir_direct, "nddsf": infrared - nir_direct}


def convert(fields, following, source: str, month: date, model_point, height: float):
    import numpy as np

    rates = {}
    corrections = {}
    for name, tolerance in NEGATIVE_TOLERANCE.items():
        # Source flux timestamps end the interval. ED2 records below label its beginning.
        original = np.append(fields[name], following[name][0])
        amounts = original[1:]
        if source == "standard":
            reset = np.arange(1, len(original)) % 24 == 1
            amounts = np.where(reset, amounts, np.diff(original))
        if np.any(amounts < -tolerance):
            hour = int(np.flatnonzero(amounts < -tolerance)[0])
            raise ValueError(f"{month}: {name} has a negative hourly amount at hour {hour}: {amounts[hour]}")
        corrections[name] = int(np.count_nonzero(amounts < 0))
        rates[name] = np.maximum(amounts, 0) / 3600.0

    def midpoint(name):
        samples = np.append(fields[name], following[name][0])
        return (samples[1:] + samples[:-1]) * 0.5

    temperature, dewpoint, pressure = map(midpoint, ("t2m", "d2m", "sp"))
    if np.any((temperature < 180) | (temperature > 340) | (dewpoint < 150) |
              (dewpoint > temperature + 0.1) | (pressure < 30000) | (pressure > 110000)):
        raise ValueError(f"{month}: temperature, dew point, or surface pressure is outside expected ranges")
    # Saturation vapour pressure at dew point (Murphy & Koop), then moist-air specific humidity.
    dewpoint = np.minimum(dewpoint, temperature)
    log_t = np.log(dewpoint)
    log_e = (54.842763 - 6763.22 / dewpoint - 4.210 * log_t + 0.000367 * dewpoint
             + np.tanh(0.0415 * (dewpoint - 218.8))
             * (53.878 - 1331.22 / dewpoint - 9.44523 * log_t + 0.014025 * dewpoint))
    vapour = np.exp(log_e)
    humidity = 0.622 * vapour / (pressure - 0.378 * vapour)
    shortwave = partition_shortwave(rates["ssrd"], pressure, *model_point, month)
    if (any(not np.isfinite(band).all() or np.any(band < 0) for band in shortwave.values())
            or not np.allclose(sum(shortwave.values()), rates["ssrd"], rtol=1e-12, atol=1e-12)):
        raise ValueError(f"{month}: invalid shortwave partition")

    values = {"hgt": np.full(len(temperature), height), "tmp": temperature, "pres": pressure,
              "sh": humidity, "ugrd": midpoint("u10"), "vgrd": midpoint("v10"),
              "prate": rates["tp"] * 1000.0, "dlwrf": rates["strd"], **shortwave}
    qc = {"month": month.strftime("%Y-%m"), "hours": len(temperature),
          "precipitation_mm": float(values["prate"].sum() * 3600),
          "shortwave_mj_m2": float(rates["ssrd"].sum() * 0.0036),
          **{f"clamped_{field}": count for field, count in corrections.items()}}
    return values, qc


def local_input_plan(directory, windows, final):
    local = {}
    remote = []
    for first, last in windows:
        paths = [directory / f"{variable}_{first:%Y-%m}.nc" for variable in VARIABLES]
        if first > final and not all(path.is_file() for path in paths):
            remote.append((first, last))
        else:
            local[first] = paths
    return local, remote


def produce(args, start: date, final: date, model_point, grid_point) -> None:
    from csv_to_ed2_met import DEFAULT_VARIABLES, MONTH_NAMES, Record, write_header, write_month_file

    last_output_month, boundary, complete_year_cycle = forcing_plan(start, final)
    last_output_day = boundary - timedelta(days=1)
    windows = list(monthly_windows(start, boundary))
    lat, lon = model_point
    grid_lat, grid_lon = grid_point
    if args.netcdf_dir:
        local_paths, boundary_windows = local_input_plan(args.netcdf_dir, windows, final)
        missing = [path for paths in local_paths.values() for path in paths if not path.is_file()]
        if missing:
            raise FileNotFoundError(f"Missing {len(missing)} requested input files; first missing: {missing[0]}")

        boundary_archives = {}
        for first, last in boundary_windows:
            logging.info("Checking ERA5 boundary data for %s through %s", first, last)
            boundary_archives[first] = next(fetch_bundles(first, last, grid_lat, grid_lon,
                                                          args.cache_dir, args.source))

        def weather(first, last):
            if first in boundary_archives:
                archive = boundary_archives[first]
                fields, units = read_bundle(archive, first, last, grid_lat, grid_lon)
                return fields, units, [str(archive)]
            paths = local_paths[first]
            members = ((path.name, path.read_bytes()) for path in paths)
            fields, units = read_weather(members, first, last, grid_lat, grid_lon, single_point=False)
            return fields, units, [str(path) for path in paths]
    else:
        archives = fetch_bundles(start, boundary, grid_lat, grid_lon, args.cache_dir, args.source)

        def weather(first, last):
            archive = next(archives)
            fields, units = read_bundle(archive, first, last, grid_lat, grid_lon)
            return fields, units, [str(archive)]

    destination = args.output_dir.resolve()
    if destination.exists():
        raise ValueError(f"Output directory already exists: {destination}. Choose a new directory.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    prefix = os.path.relpath(destination / PREFIX, args.run_dir.resolve())
    header = os.path.relpath(destination / "ED_MET_DRIVER_HEADER", args.run_dir.resolve())
    header_in_namelist = header.replace("'", "''")
    inputs = []
    summary = []
    with TemporaryDirectory(prefix=".ed2-forcing-", dir=destination.parent) as scratch:
        result = Path(scratch) / "forcing"
        result.mkdir()
        fields, units, paths = weather(*windows[0])
        check_units(units)
        inputs.extend(paths)
        output_count = len(windows) - 1
        for index in range(output_count):
            first, _ = windows[index]
            if index + 1 < len(windows):
                following, units, paths = weather(*windows[index + 1])
                check_units(units)
                inputs.extend(paths)
            values, qc = convert(fields, following, args.source, first, model_point, args.reference_height)
            begin = datetime.combine(first, time.min, tzinfo=timezone.utc)
            records = [Record(begin + timedelta(hours=hour), lon, lat,
                              {name: array[hour] for name, array in values.items()})
                       for hour in range(qc["hours"])]
            filename = result / f"{PREFIX}{first.year:04d}{MONTH_NAMES[first.month - 1]}.h5"
            write_month_file(filename, records, DEFAULT_VARIABLES, [lon], [lat], False)
            qc = inspect_hdf5_month(filename, qc, first, model_point)
            qc["lookahead"] = first > final
            summary.append(qc)
            fields = following
            logging.info("Prepared %s", filename.name)

        # Header convention 2 labels each hourly average by the beginning of its interval.
        write_header(result / "ED_MET_DRIVER_HEADER", prefix, DEFAULT_VARIABLES, [lon], [lat],
                     1.0, 1.0, 3600.0, 2, {})
        (result / "ed2_met_namelist.txt").write_text(
            f"NL%POI_LAT = {lat}\nNL%POI_LON = {lon}\n"
            f"NL%ED_MET_DRIVER_DB = '{header_in_namelist}'\n"
            f"NL%METCYC1 = {start.year}\nNL%METCYCF = {last_output_month.year}\n"
        )
        with (result / "monthly_qc.csv").open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
            writer.writeheader()
            writer.writerows(summary)
        write_diagnostic_plot(summary, result / "met_summary.png")
        metadata = {
            "source": ARCO_DATASET if args.source == "arco" else DATASET,
            "source_accumulations": "hourly" if args.source == "arco" else "daily forecast",
            "ed2_point_lat_lon": model_point, "source_cell_lat_lon": grid_point,
            "time_convention": "UTC, interval start, 3600 s",
            "reference_height_m": args.reference_height,
            "requested_period": [str(start), str(next_month(final) - timedelta(days=1))],
            "forcing_end_with_lookahead": str(last_output_day),
            "complete_calendar_year_cycle": complete_year_cycle,
            "diagnostic_plot": "met_summary.png",
            "input_files": inputs,
        }
        (result / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
        result.rename(destination)
    logging.info("ED2 meteorology ready in %s", destination)


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="ed2_met_download.sh",
        description="Download ERA5-Land or convert monthly NetCDF files into ED2 HDF5 forcing.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=r"""
Examples from ~/ED2/ecmwf_tools:
  ./ed2_met_download.sh --setup
  ./ed2_met_download.sh \
    --start-month 2011-01 --end-month 2011-01 --reference-height 150 \
    --dry-run

This command previews the request. Remove --dry-run to download and prepare
the HDF5 forcing. Raw data use a folder named for the ERA5 grid cell and dates;
HDF5 output uses a folder named for the requested site and dates. Sites that
map to the same ERA5 cell reuse the raw cache. For offline conversion of existing
NetCDF files, use this example and choose a new output directory:
  ./ed2_met_download.sh \
    --start-month 2011-01 --end-month 2011-01 --reference-height 150 \
    --point 64.09 19.70 --source standard --netcdf-dir ./svartberget/downloads/svb_met \
    --output-dir ../projects/fla/scratch/met/svartberget-standard-2011-01

See README.md for reference-height guidance and how to connect the generated
HDF5 files to an ED2 namelist. Processing is month by month, and met_summary.png
plots monthly summaries rather than every hourly value.
""",
    )
    parser.add_argument("--start-month", type=parse_month, required=True, metavar="YYYY-MM",
                        help="First month to simulate")
    parser.add_argument("--end-month", type=parse_month, required=True, metavar="YYYY-MM",
                        help="Last month to simulate, inclusive")
    parser.add_argument("--point", nargs=2, type=float, metavar=("LAT", "LON"), default=DEFAULT_POINT,
                        help="Site latitude and longitude (default: FLA, 64.09 19.42)")
    parser.add_argument("--reference-height", type=float, required=True, metavar="METRES",
                        help="Forcing reference height above ground in metres")
    parser.add_argument("--source", choices=("arco", "standard"),
                        help="ERA5-Land product (default for online downloads: arco)")
    parser.add_argument("--dataset-name", help="Custom name for both raw-download and HDF5 output folders")
    parser.add_argument("--output-dir", type=Path,
                        help="HDF5 output folder (default for online downloads: outputs/<name>)")
    parser.add_argument("--download-dir", "--cache-dir", dest="cache_dir", type=Path,
                        help="Raw cache folder (default is based on ERA5 grid cell and dates)")
    parser.add_argument("--run-dir", type=Path, default=PROJECT / "config",
                        help="ED2 config directory for paths in the output header (default: projects/fla/config)")
    parser.add_argument("--netcdf-dir", type=Path,
                        help="Read requested months locally; fetch missing lookahead from CDS. Requires --source and --output-dir")
    parser.add_argument("--dry-run", action="store_true",
                        help="Preview CDS requests; do not download or create outputs")
    if len(sys.argv) == 1:
        parser.print_help()
        return
    args = parser.parse_args()
    lat, lon = args.point
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        parser.error("--point must be a latitude and longitude in decimal degrees")
    if not 0 < args.reference_height < float("inf"):
        parser.error("--reference-height must be a finite positive value")
    _, boundary, _ = forcing_plan(args.start_month, args.end_month)
    if not date(1950, 1, 1) <= args.start_month <= args.end_month or boundary > date.today():
        parser.error("Choose ordered months from 1950 onward with the required ED2 boundary data available")
    if not args.run_dir.is_dir():
        parser.error(f"--run-dir does not exist: {args.run_dir}")
    if args.netcdf_dir and args.source is None:
        parser.error("--netcdf-dir requires --source to specify the files' accumulation convention")
    args.source = args.source or "arco"
    grid = tuple(map(grid_coordinate, args.point))
    if not args.netcdf_dir:
        custom_name = args.dataset_name is not None
        dataset_name = args.dataset_name or automatic_dataset_name(
            args.source, tuple(args.point), args.start_month, args.end_month
        )
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", dataset_name) or dataset_name in {".", ".."}:
            parser.error("--dataset-name may contain only letters, numbers, dot, underscore, and hyphen")
        args.dataset_name = dataset_name
        if args.cache_dir is None:
            cache_name = (dataset_name if custom_name else automatic_download_name(
                args.source, grid, args.start_month, args.end_month
            ))
            args.cache_dir = DEFAULT_OUTPUT / cache_name
        args.output_dir = args.output_dir or TOOLS_DIR / "outputs" / dataset_name
    elif args.output_dir is None:
        parser.error("--output-dir is required when using --netcdf-dir")
    else:
        args.cache_dir = args.cache_dir or DEFAULT_OUTPUT
    if not args.dry_run:
        # Skip routine font discovery messages from macOS system fonts.
        logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
        try:
            import matplotlib  # noqa: F401
        except ImportError:
            parser.error("Matplotlib is required for the diagnostic plot. Run ./ed2_met_download.sh --setup first.")
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.info("ED2 point %.5f, %.5f; ERA5-Land cell %.1f, %.1f", lat, lon, *grid)
    if not args.netcdf_dir:
        logging.info("Raw download/cache folder: %s", args.cache_dir)
    logging.info("ED2 HDF5 output folder: %s", args.output_dir)
    if args.dry_run:
        if args.netcdf_dir:
            local, remote = local_input_plan(args.netcdf_dir, monthly_windows(args.start_month, boundary), args.end_month)
            for paths in local.values():
                for path in paths:
                    print(path)
            for first, last in remote:
                list(fetch_bundles(first, last, *grid, args.cache_dir, args.source, dry_run=True))
        else:
            list(fetch_bundles(args.start_month, boundary, *grid, args.cache_dir, args.source, dry_run=True))
        return
    try:
        produce(args, args.start_month, args.end_month, args.point, grid)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f"ED2 forcing preparation failed: {exc}\n")


if __name__ == "__main__":
    main()
