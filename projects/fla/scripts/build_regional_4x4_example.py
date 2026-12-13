#!/usr/bin/env python3
"""Build the synthetic 4x4 regional ED2 initial files from editable CSV rows."""

from __future__ import annotations

import csv
import math
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "projects/fla/data/synthetic/initial_conditions_1991"
STAGING = BASE / "regional_4x4"
OUTPUT = ROOT / "projects/fla/scratch/inputs/initial_conditions_1991/regional_4x4/inits"
PREFIX = "fla_1991_region."

# These centers correspond to the bounds and GRID_RES in ED2IN-fla-initial-conditions-example.
LATITUDES = (64.048, 64.076, 64.104, 64.132)
LONGITUDES = (19.658, 19.686, 19.714, 19.742)
FILES = ("ed22_sites.csv", "ed22_patches.csv", "ed22_cohorts.csv")


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError(f"Missing header: {path}")
        rows = [{key: value.strip() for key, value in row.items()} for row in reader]
    return list(reader.fieldnames), rows


def write_csv(path: Path, columns: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def seed_staging() -> None:
    STAGING.mkdir(parents=True, exist_ok=True)
    cells_path = STAGING / "cells.csv"
    if not cells_path.exists():
        rows = []
        for row_number, lat in enumerate(LATITUDES, start=1):
            for col_number, lon in enumerate(LONGITUDES, start=1):
                rows.append({"cell_id": f"r{row_number}c{col_number}",
                             "latitude": f"{lat:.3f}", "longitude": f"{lon:.3f}"})
        write_csv(cells_path, ["cell_id", "latitude", "longitude"], rows)

    cells = read_csv(cells_path)[1]
    for name in FILES:
        destination = STAGING / name
        if destination.exists():
            continue  # Preserve the user's edits on every rebuild.
        columns, source_rows = read_csv(BASE / name)
        rows = []
        for cell in cells:
            cell_id = cell["cell_id"]
            for number, source in enumerate(source_rows, start=1):
                row = dict(source)
                row["cell_id"] = cell_id
                row["sname"] = f"{cell_id}_site"
                if "pname" in row:
                    row["pname"] = f"{cell_id}_patch"
                if "cname" in row:
                    row["cname"] = f"{cell_id}_cohort_{number:02d}"
                rows.append(row)
        write_csv(destination, ["cell_id", *columns], rows)


def verify_cells(cells: list[dict[str, str]]) -> None:
    expected = {(f"r{row}c{col}", lat, lon)
                for row, lat in enumerate(LATITUDES, start=1)
                for col, lon in enumerate(LONGITUDES, start=1)}
    actual = {(cell["cell_id"], float(cell["latitude"]), float(cell["longitude"]))
              for cell in cells}
    if len(cells) != 16 or actual != expected:
        raise ValueError("cells.csv must match the 16 centers in the regional ED2IN; "
                         "change both the grid and this builder together")


def grouped_rows(path: Path, cells: list[dict[str, str]]) -> tuple[list[str], dict[str, list[dict[str, str]]]]:
    columns, rows = read_csv(path)
    if not columns or columns[0] != "cell_id":
        raise ValueError(f"{path}: first column must be cell_id")
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    valid_ids = {cell["cell_id"] for cell in cells}
    for row in rows:
        cell_id = row["cell_id"]
        if cell_id not in valid_ids:
            raise ValueError(f"{path}: unknown cell_id {cell_id!r}")
        if any(row.get(column, "") == "" for column in columns):
            raise ValueError(f"{path}: blank value in cell {cell_id}")
        grouped[cell_id].append(row)
    if set(grouped) != valid_ids:
        raise ValueError(f"{path}: every regional cell needs at least one row")
    return columns[1:], grouped


def build() -> None:
    seed_staging()
    cells = read_csv(STAGING / "cells.csv")[1]
    verify_cells(cells)
    tables = {name: grouped_rows(STAGING / name, cells) for name in FILES}
    for cell in cells:
        cell_id = cell["cell_id"]
        sites = tables["ed22_sites.csv"][1][cell_id]
        patches = tables["ed22_patches.csv"][1][cell_id]
        cohorts = tables["ed22_cohorts.csv"][1][cell_id]
        site_names = {row["sname"] for row in sites}
        patch_names = {(row["sname"], row["pname"]) for row in patches}
        if len(site_names) != len(sites) or len(patch_names) != len(patches):
            raise ValueError(f"{cell_id}: duplicate site or patch name")
        if any(row["sname"] not in site_names for row in patches):
            raise ValueError(f"{cell_id}: patch refers to missing site")
        if any((row["sname"], row["pname"]) not in patch_names for row in cohorts):
            raise ValueError(f"{cell_id}: cohort refers to missing patch")
        if not math.isclose(sum(float(row["area"]) for row in sites), 1.0, abs_tol=1e-6):
            raise ValueError(f"{cell_id}: site areas must sum to 1")
        for site_name in site_names:
            if not math.isclose(sum(float(row["area"]) for row in patches
                                    if row["sname"] == site_name), 1.0, abs_tol=1e-6):
                raise ValueError(f"{cell_id}/{site_name}: patch areas must sum to 1")

    OUTPUT.mkdir(parents=True, exist_ok=True)
    expected_paths = set()
    for cell in cells:
        lat = format(float(cell["latitude"]), ".10g")
        lon = format(float(cell["longitude"]), ".10g")
        stem = f"{PREFIX}lat{lat}lon{lon}"
        for name, suffix in zip(FILES, ("sss", "pss", "css")):
            expected_paths.add(OUTPUT / f"{stem}.{suffix}")
    existing_paths = {path for suffix in ("sss", "pss", "css")
                      for path in OUTPUT.glob(f"{PREFIX}*.{suffix}")}
    if existing_paths - expected_paths:
        raise ValueError("Unexpected old initialization files remain in the output directory; "
                         "review them before rebuilding")

    for cell in cells:
        cell_id = cell["cell_id"]
        lat = format(float(cell["latitude"]), ".10g")
        lon = format(float(cell["longitude"]), ".10g")
        stem = f"{PREFIX}lat{lat}lon{lon}"
        for name, suffix in zip(FILES, ("sss", "pss", "css")):
            columns, grouped = tables[name]
            destination = OUTPUT / f"{stem}.{suffix}"
            with destination.open("w", encoding="utf-8") as handle:
                handle.write(" ".join(columns) + "\n")
                for row in grouped[cell_id]:
                    handle.write(" ".join(row[column] for column in columns) + "\n")
    print(f"Wrote {len(expected_paths)} ED2 initialization files for {len(cells)} polygons to {OUTPUT}")


if __name__ == "__main__":
    build()
