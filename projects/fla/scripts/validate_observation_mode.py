#!/usr/bin/env python3
"""Initialize and validate isolated synthetic, example, or real observation folders."""
import argparse
import csv
import datetime as dt
import json
import math
from pathlib import Path

from prepare_catchment_demo import ROOT, SCHEMAS

MODES = ("synthetic", "external_example", "real")
DATA = ROOT / "projects/fla/data"


def location(mode, directory):
    if directory:
        return directory.resolve()
    if mode == "synthetic":
        return DATA / "synthetic/catchment_100ha/observations"
    return DATA / mode / "observations"


def init(mode, folder):
    folder.mkdir(parents=True, exist_ok=True)
    marker = folder / "MODE.json"
    if marker.exists() and json.loads(marker.read_text())["mode"] != mode:
        raise ValueError("Folder already belongs to another data mode")
    if not marker.exists():
        marker.write_text(json.dumps({"mode": mode, "description": "Observation mode isolation marker"}, indent=2) + "\n")
    for name, header in SCHEMAS.items():
        target = folder / f"{name}.csv"
        if not target.exists():
            target.write_text(header + "\n")
    print(f"Initialized {mode} observation folder: {folder}")


def load(folder, name):
    path = folder / f"{name}.csv"
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        expected = SCHEMAS[name].split(",")
        if reader.fieldnames != expected:
            raise ValueError(f"{path}: expected columns {expected}")
        return list(reader)


def number(value, label, low=None, high=None):
    x = float(value)
    if not math.isfinite(x) or (low is not None and x < low) or (high is not None and x > high):
        raise ValueError(f"{label}: invalid numeric value {value!r}")
    return x


def validate(mode, folder):
    marker = folder / "MODE.json"
    if not marker.exists() or json.loads(marker.read_text()).get("mode") != mode:
        raise ValueError(f"{folder}: missing or mismatched MODE.json")
    rows = {name: load(folder, name) for name in SCHEMAS}
    for name, table in rows.items():
        if any(row["data_mode"] != mode for row in table):
            raise ValueError(f"{name}: data_mode mismatch")
    catchments = rows["catchment_metadata"]
    stands = rows["forest_stands"]
    inventory = rows["forest_inventory"]
    if len(catchments) != 1 or not stands or not inventory:
        raise ValueError("Need one catchment plus nonempty stands and inventory")
    catchment = catchments[0]
    area = number(catchment["area_ha"], "area_ha", low=1e-9)
    number(catchment["latitude"], "latitude", low=-90, high=90)
    number(catchment["longitude"], "longitude", low=-180, high=180)
    if not math.isclose(sum(number(row["area_ha"], "stand area", low=1e-9) for row in stands), area, rel_tol=1e-6):
        raise ValueError("Stand areas do not sum to catchment area")
    stand_ids = {row["stand_id"] for row in stands}
    if len(stand_ids) != len(stands) or any(row["catchment_id"] != catchment["catchment_id"] for row in stands):
        raise ValueError("Duplicate stand or unknown catchment ID")
    for row in inventory:
        if row["stand_id"] not in stand_ids:
            raise ValueError("Inventory refers to unknown stand")
        if row["record_type"] not in ("individual_tree", "grouped_density"):
            raise ValueError("Inventory record_type must identify tree or grouped density")
        if int(row["pft"]) not in range(1, 18):
            raise ValueError("PFT outside installed ED2 range 1..17")
        number(row["dbh_cm"], "DBH", low=1e-9)
        number(row["stems_per_ha"], "stems_per_ha", low=0)
        number(row["plot_area_m2"], "plot_area_m2", low=1e-9)
    for row in rows["soil_properties"]:
        texture = sum(number(row[key], key, low=0, high=100) for key in ("sand_pct", "silt_pct", "clay_pct"))
        if not math.isclose(texture, 100, abs_tol=0.1):
            raise ValueError("Soil texture must sum to 100%")
        if number(row["depth_bottom_cm"], "depth_bottom_cm", low=0) <= number(row["depth_top_cm"], "depth_top_cm", low=0):
            raise ValueError("Soil layer bottom must exceed top")
    for row in rows["forest_biomass"]:
        names = ("stem_biomass_Mg_ha", "branch_biomass_Mg_ha", "foliage_biomass_Mg_ha", "root_biomass_Mg_ha")
        if all(row[k] for k in names + ("total_biomass_Mg_ha",)):
            total = sum(number(row[k], k, low=0) for k in names)
            if not math.isclose(total, number(row["total_biomass_Mg_ha"], "total biomass", low=0), abs_tol=0.02):
                raise ValueError("Biomass components do not sum")
    for row in rows["eddy_flux"]:
        start = dt.datetime.fromisoformat(row["timestamp_start"])
        end = dt.datetime.fromisoformat(row["timestamp_end"])
        if start.tzinfo is None or end.tzinfo is None or end <= start:
            raise ValueError("Flux timestamps must be timezone aware and ordered")
        if mode == "synthetic" and all(row[k] for k in ("NEE_umol_CO2_m2_s", "RECO_umol_CO2_m2_s", "GPP_umol_CO2_m2_s")):
            residual = number(row["NEE_umol_CO2_m2_s"], "NEE") - number(row["RECO_umol_CO2_m2_s"], "RECO") + number(row["GPP_umol_CO2_m2_s"], "GPP")
            if abs(residual) > 2e-5:
                raise ValueError("Synthetic NEE arithmetic invalid")
    for row in rows["catchment_discharge"]:
        if row["discharge_m3_s"]:
            number(row["discharge_m3_s"], "discharge_m3_s", low=0)
    print(f"Validated {mode}: {len(stands)} stands, {len(inventory)} inventory rows, {len(rows['eddy_flux'])} flux intervals")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("init", "validate"))
    parser.add_argument("--mode", choices=MODES, default="synthetic")
    parser.add_argument("--directory", type=Path)
    args = parser.parse_args()
    folder = location(args.mode, args.directory)
    if args.command == "init":
        init(args.mode, folder)
    else:
        validate(args.mode, folder)


if __name__ == "__main__":
    main()
