#!/usr/bin/env python3
"""Download restartable hourly ERA5-Land NetCDF bundles for an ED2 point.

Install cdsapi and netCDF4 for live downloads. Configure Copernicus CDS
credentials and accept the ERA5-Land hourly dataset terms before running.
The files contain source values. Convert them to ED2 forcing separately.
"""

from __future__ import annotations

import argparse
import calendar
from datetime import date, datetime, time, timedelta
from decimal import Decimal, ROUND_HALF_UP
import json
import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep
from zipfile import BadZipFile, ZipFile, is_zipfile


DATASET = "reanalysis-era5-land"
ARCO_DATASET = "reanalysis-era5-land-timeseries"
VARIABLES = {
    "d2m": "2m_dewpoint_temperature",
    "sp": "surface_pressure",
    "ssrd": "surface_solar_radiation_downwards",
    "strd": "surface_thermal_radiation_downwards",
    "t2m": "2m_temperature",
    "tp": "total_precipitation",
    "u10": "10m_u_component_of_wind",
    "v10": "10m_v_component_of_wind",
}
HOURS = [f"{hour:02d}:00" for hour in range(24)]
DEFAULT_POINT = (64.09, 19.42)
DEFAULT_OUTPUT = Path(__file__).resolve().parents[3] / "ecmwf_tools" / "cache"


def grid_coordinate(value: float) -> float:
    rounded = Decimal(str(value)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return float(rounded) or 0.0


def monthly_windows(first: date, last: date):
    while first <= last:
        month_end = date(first.year, first.month, calendar.monthrange(first.year, first.month)[1])
        end = min(last, month_end)
        yield first, end
        first = end + timedelta(days=1)


def read_weather(members, first: date, last: date, latitude: float, longitude: float,
                 *, single_point: bool = True):
    import netCDF4
    import numpy as np

    hours = 24 * ((last - first).days + 1)
    start = datetime.combine(first, time.min)
    timestamps = [start + timedelta(hours=hour) for hour in range(hours)]
    fields = {}
    units = {}
    aliases = {name: key for key, name in VARIABLES.items()}
    aliases.update({key: key for key in VARIABLES})
    for member, content in members:
        with netCDF4.Dataset(member, memory=content) as data:
            names = aliases.keys() & data.variables.keys()
            if not names:
                continue
            indices = {}
            for names_for_axis, coordinate in ((("latitude", "lat"), latitude),
                                                (("longitude", "lon"), longitude)):
                name = next((name for name in names_for_axis if name in data.variables), None)
                if name is None:
                    raise ValueError(f"{member} has no {names_for_axis[0]} coordinate")
                axis = data.variables[name]
                values = np.ma.filled(axis[:], np.nan)
                delta = values - coordinate
                if names_for_axis[0] == "longitude":
                    delta = (delta + 180) % 360 - 180
                match = np.flatnonzero(np.abs(delta) <= 1e-5)
                if len(match) != 1 or (single_point and values.size != 1) or values.ndim > 1:
                    raise ValueError(f"{member} does not have the requested {names_for_axis[0]} {coordinate}: {values}")
                if axis.dimensions:
                    indices[axis.dimensions[0]] = int(match[0])

            name = next((name for name in ("valid_time", "time") if name in data.variables), None)
            if name is None:
                raise ValueError(f"{member} has no time coordinate")
            clock = data.variables[name]
            if not getattr(clock, "units", None) or len(clock.dimensions) != 1:
                raise ValueError(f"{member} has an unsupported time coordinate")
            expected = netCDF4.date2num(timestamps, clock.units, getattr(clock, "calendar", "standard"))
            actual = clock[:].compressed()
            start_index = np.searchsorted(actual, expected[0]) if not single_point else 0
            end_index = start_index + hours
            if not np.array_equal(actual[start_index:end_index], expected) or (single_point and actual.size != hours):
                raise ValueError(f"{member} does not contain the requested UTC hours")
            time_dimension = clock.dimensions[0]
            indices[time_dimension] = slice(start_index, end_index)
            for name in sorted(names):
                field = aliases[name]
                variable = data.variables[name]
                if field in fields or set(variable.dimensions) - indices.keys() or time_dimension not in variable.dimensions:
                    raise ValueError(f"{member} has ambiguous dimensions or duplicate data for {field}")
                values = variable[tuple(indices[dim] for dim in variable.dimensions)].compressed()
                if values.size != hours or not np.isfinite(values).all():
                    raise ValueError(f"{member} has missing or unexpected values for {field}")
                fields[field] = values.astype(np.float64)
                units[field] = getattr(variable, "units", "")

    if missing := VARIABLES.keys() - fields.keys():
        raise ValueError(f"Missing NetCDF variables: {', '.join(sorted(missing))}")
    return fields, units


def read_bundle(path: Path, first: date, last: date, latitude: float, longitude: float):
    with ZipFile(path) as archive:
        members = ((member, archive.read(member)) for member in archive.namelist()
                   if member.lower().endswith((".nc", ".nc4", ".netcdf")))
        return read_weather(members, first, last, latitude, longitude)


def validate_bundle(path: Path, first: date, last: date, latitude: float, longitude: float) -> None:
    read_bundle(path, first, last, latitude, longitude)


def download_chunk(client, request: dict, target: Path, validate, retries: int, dataset: str = DATASET) -> None:
    with TemporaryDirectory(prefix=".era5-", dir=target.parent) as scratch:
        payload = Path(scratch) / "download"
        bundle = Path(scratch) / target.name
        for attempt in range(1, retries + 1):
            try:
                payload.unlink(missing_ok=True)
                client.retrieve(dataset, request).download(str(payload))
                if is_zipfile(payload):
                    payload.replace(bundle)
                else:
                    with ZipFile(bundle, "w") as archive:
                        archive.write(payload, "era5-land.nc")
                validate(bundle)
                bundle.replace(target)
                return
            except Exception:
                if attempt == retries:
                    raise
                logging.warning("Attempt %d/%d failed for %s; retrying", attempt, retries, target.name)
                sleep(min(60, 10 * attempt))


def request_for_month(first: date, last: date, lat: float, lon: float, source: str):
    request = {"variable": list(VARIABLES.values()), "data_format": "netcdf"}
    if source == "arco":
        request.update(location={"latitude": lat, "longitude": lon}, date=f"{first}/{last}")
        return ARCO_DATASET, request
    request.update(year=f"{first.year:04d}", month=f"{first.month:02d}",
                   day=[f"{day:02d}" for day in range(first.day, last.day + 1)],
                   time=HOURS, area=[lat, lon, lat, lon], download_format="zip")
    return DATASET, request


def bundle_path(root: Path, first: date, last: date, lat: float, lon: float, source: str) -> Path:
    prefix = "era5_land_arco" if source == "arco" else "era5_land"
    return root / f"{prefix}_{lat:+05.1f}_{lon:+06.1f}_{first:%Y%m%d}_{last:%Y%m%d}.zip"


def fetch_bundles(first: date, last: date, lat: float, lon: float, root: Path,
                  source: str, retries: int = 3, *, dry_run: bool = False):
    client = None
    for first, last in monthly_windows(first, last):
        target = bundle_path(root, first, last, lat, lon, source)
        dataset, request = request_for_month(first, last, lat, lon, source)
        if dry_run:
            print(json.dumps({"dataset": dataset, "target": str(target), "request": request}))
            continue

        def validate(path: Path) -> None:
            validate_bundle(path, first, last, lat, lon)

        if target.is_file():
            try:
                validate(target)
            except (BadZipFile, OSError, ValueError, RuntimeError) as exc:
                logging.warning("Cached bundle failed validation: %s (%s)", target, exc)
            else:
                logging.info("Reusing %s", target)
                yield target
                continue

        if client is None:
            import cdsapi

            client = cdsapi.Client(debug=False, timeout=600)
        target.parent.mkdir(parents=True, exist_ok=True)
        logging.info("Downloading %s", target)
        download_chunk(client, request, target, validate, retries, dataset)
        logging.info("Saved %s", target)
        yield target


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-date", required=True, type=date.fromisoformat)
    parser.add_argument("--end-date", required=True, type=date.fromisoformat)
    parser.add_argument("--point", nargs=2, type=float, metavar=("LAT", "LON"), default=DEFAULT_POINT,
                        help="Requested point in decimal degrees (default: FLA at 64.09, 19.42)")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--source", choices=("standard", "arco"), default="standard")
    parser.add_argument("--retries", type=int, default=3, help="Download attempts per month")
    parser.add_argument("--dry-run", action="store_true", help="Print requests without writing files")
    args = parser.parse_args()
    latitude, longitude = args.point
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        parser.error("--point must be a latitude and longitude in decimal degrees")
    if not date(1950, 1, 1) <= args.start_date <= args.end_date <= date.today():
        parser.error("Choose an ordered date range from 1950-01-01 through today")
    if args.retries < 1:
        parser.error("--retries must be at least one")

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    lat, lon = map(grid_coordinate, args.point)
    logging.info("Requested point %.5f, %.5f; ERA5-Land grid cell %.1f, %.1f", latitude, longitude, lat, lon)
    for _ in fetch_bundles(args.start_date, args.end_date, lat, lon, args.output_dir,
                           args.source, args.retries, dry_run=args.dry_run):
        pass


if __name__ == "__main__":
    main()
