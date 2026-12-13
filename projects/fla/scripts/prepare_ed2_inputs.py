#!/usr/bin/env python3
"""Prepare and validate hourly ED2 meteorology for a single site."""

from __future__ import annotations

import argparse
import csv
from datetime import date, datetime, time, timedelta, timezone
import json
import logging
import os
from pathlib import Path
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
PROJECT = Path(__file__).resolve().parents[1]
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


def produce(args, start: date, final: date, model_point, grid_point) -> None:
    sys.path.insert(0, str(PROJECT.parents[1] / "scripts"))
    from csv_to_ed2_met import DEFAULT_VARIABLES, MONTH_NAMES, Record, write_header, write_month_file

    last_output_month, boundary = forcing_window(final)
    last_output_day = boundary - timedelta(days=1)
    windows = list(monthly_windows(start, boundary))
    lat, lon = model_point
    grid_lat, grid_lon = grid_point
    if args.netcdf_dir:
        def weather(first, last):
            paths = [args.netcdf_dir / f"{variable}_{first:%Y-%m}.nc" for variable in VARIABLES]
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
        for (first, _), following_window in zip(windows, windows[1:]):
            following, units, paths = weather(*following_window)
            check_units(units)
            inputs.extend(paths)
            values, qc = convert(fields, following, args.source, first, model_point, args.reference_height)
            begin = datetime.combine(first, time.min, tzinfo=timezone.utc)
            records = [Record(begin + timedelta(hours=hour), lon, lat,
                              {name: array[hour] for name, array in values.items()})
                       for hour in range(qc["hours"])]
            filename = result / f"{PREFIX}{first.year:04d}{MONTH_NAMES[first.month - 1]}.h5"
            write_month_file(filename, records, DEFAULT_VARIABLES, [lon], [lat], False)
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
        metadata = {
            "source": ARCO_DATASET if args.source == "arco" else DATASET,
            "source_accumulations": "hourly" if args.source == "arco" else "daily forecast",
            "ed2_point_lat_lon": model_point, "source_cell_lat_lon": grid_point,
            "time_convention": "UTC, interval start, 3600 s",
            "reference_height_m": args.reference_height,
            "requested_period": [str(start), str(next_month(final) - timedelta(days=1))],
            "forcing_end_with_lookahead": str(last_output_day),
            "input_files": inputs,
        }
        (result / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
        result.rename(destination)
    logging.info("ED2 meteorology ready in %s", destination)


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="run_ed2_meteorology.sh",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=r"""
Examples from ~/ED2/ecmwf_tools:
  ./run_ed2_meteorology.sh --setup
  ./run_ed2_meteorology.sh \
    --start-month 2011-01 --end-month 2011-01 --reference-height 150 \
    --output-dir ../projects/fla/scratch/met/fla-arco-2011-01 --dry-run

Remove --dry-run to download and prepare the forcing. For offline conversion
of the existing Svartberget files, choose a point within their grid:
  ./run_ed2_meteorology.sh \
    --start-month 2011-01 --end-month 2011-01 --reference-height 150 \
    --point 64.09 19.70 --source standard --netcdf-dir ./svartberget/downloads/svb_met \
    --output-dir ../projects/fla/scratch/met/svartberget-standard-2011-01

The 150 m example reproduces the legacy FLA forcing reference height.
Choose an above-canopy height for your experiment. The pipeline generates
two lookahead months for ED2 and reads the first hour of the following month.
Apply ed2_met_namelist.txt to a copy of your ED2 point namelist before running.
See README.md in ~/ED2/ecmwf_tools for setup, outputs, and ED2 run commands.
""",
    )
    parser.add_argument("--start-month", type=parse_month, required=True, metavar="YYYY-MM",
                        help="First month of the intended simulation period")
    parser.add_argument("--end-month", type=parse_month, required=True, metavar="YYYY-MM",
                        help="Last month of the intended simulation period, inclusive")
    parser.add_argument("--point", nargs=2, type=float, metavar=("LAT", "LON"), default=DEFAULT_POINT,
                        help="ED2 site coordinates in decimal degrees (default: FLA at 64.09, 19.42)")
    parser.add_argument("--reference-height", type=float, required=True, metavar="METRES",
                        help="ED2 forcing reference height above ground; choose an appropriate above-canopy height")
    parser.add_argument("--source", choices=("arco", "standard"), help="Default for CDS downloads: arco")
    parser.add_argument("--output-dir", type=Path, required=True, help="New directory for ED2-ready forcing")
    parser.add_argument("--cache-dir", type=Path, default=DEFAULT_OUTPUT,
                        help="Raw NetCDF cache (default: ~/ED2/ecmwf_tools/cache)")
    parser.add_argument("--run-dir", type=Path, default=PROJECT / "config",
                        help="ED2 working directory for relative paths (default: projects/fla/config)")
    parser.add_argument("--netcdf-dir", type=Path,
                        help="Use existing VARIABLE_YYYY-MM.nc files; specify --source")
    parser.add_argument("--dry-run", action="store_true", help="Print the input requests without downloading")
    if len(sys.argv) == 1:
        parser.print_help()
        return
    args = parser.parse_args()
    lat, lon = args.point
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        parser.error("--point must be a latitude and longitude in decimal degrees")
    if not 0 < args.reference_height < float("inf"):
        parser.error("--reference-height must be a finite positive value")
    _, boundary = forcing_window(args.end_month)
    if not date(1950, 1, 1) <= args.start_month <= args.end_month or boundary > date.today():
        parser.error("Choose ordered months from 1950 onward with two lookahead months and their boundary available")
    if not args.run_dir.is_dir():
        parser.error(f"--run-dir does not exist: {args.run_dir}")
    if args.netcdf_dir and args.source is None:
        parser.error("--netcdf-dir requires --source to specify the files' accumulation convention")
    args.source = args.source or "arco"
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    grid = tuple(map(grid_coordinate, args.point))
    logging.info("ED2 point %.5f, %.5f; ERA5-Land cell %.1f, %.1f", lat, lon, *grid)
    if args.dry_run:
        if args.netcdf_dir:
            for first, _ in monthly_windows(args.start_month, boundary):
                for field in VARIABLES:
                    print(args.netcdf_dir / f"{field}_{first:%Y-%m}.nc")
        else:
            list(fetch_bundles(args.start_month, boundary, *grid, args.cache_dir, args.source, dry_run=True))
        return
    try:
        produce(args, args.start_month, args.end_month, args.point, grid)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f"ED2 forcing preparation failed: {exc}\n")


if __name__ == "__main__":
    main()
