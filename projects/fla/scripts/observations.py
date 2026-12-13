#!/usr/bin/env python3
"""Create and validate strictly separated FLA observation-data modes."""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import h5py


ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "projects/fla/observations"
MET = ROOT / "projects/fla/scratch/met"
MODES = ("synthetic", "external_example", "real")
SCHEMAS = {
    "catchment_metadata.csv": "catchment_id,catchment_name,latitude,longitude,area_ha,elevation_m,crs",
    "forest_stands.csv": "stand_id,catchment_id,area_ha,stand_age,establishment_year,dominant_species,soil_unit_id,management_type,observation_year",
    "forest_inventory.csv": "plot_id,stand_id,tree_id,species,pft,dbh_cm,height_m,stems_per_ha,plot_area_m2,observation_year",
    "forest_biomass.csv": "plot_id,stand_id,species,observation_year,stem_biomass_Mg_ha,branch_biomass_Mg_ha,foliage_biomass_Mg_ha,root_biomass_Mg_ha,total_biomass_Mg_ha",
    "soil_properties.csv": "soil_unit_id,stand_id,depth_top_cm,depth_bottom_cm,sand_pct,silt_pct,clay_pct,bulk_density_g_cm3,organic_matter_pct,ph,rock_fragment_pct",
    "soil_carbon_nitrogen.csv": "soil_unit_id,depth_top_cm,depth_bottom_cm,soil_carbon_g_kg,soil_nitrogen_g_kg,soil_carbon_stock_kg_m2,observation_year",
    "eddy_flux.csv": "timestamp_start,timestamp_end,NEE_umol_CO2_m2_s,GPP_umol_CO2_m2_s,RECO_umol_CO2_m2_s,LE_W_m2,H_W_m2,air_temperature_C,VPD_kPa,SW_IN_W_m2,precipitation_mm,quality_flag,data_origin",
    "catchment_discharge.csv": "datetime,catchment_id,discharge_m3_s,quality_flag",
    "soil_monitoring.csv": "datetime,soil_unit_id,depth_cm,soil_moisture_m3_m3,soil_temperature_C,quality_flag",
    "forest_management.csv": "stand_id,event_date,event_type,harvest_fraction,removed_basal_area_m2_ha,removed_biomass_Mg_ha,target_species,notes",
    "branch_turnover.csv": "plot_id,stand_id,species,observation_year,dbh_cm,tree_height_m,branch_biomass_kg_tree,branch_litterfall_kg_C_ha_year,branch_turnover_rate,measurement_method",
}


def write_rows(path: Path, rows: list[dict]):
    columns = SCHEMAS[path.name].split(",")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def read_rows(path: Path):
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != SCHEMAS[path.name].split(","):
            raise ValueError(f"{path}: columns do not match schema")
        return list(reader)


def make_templates():
    for name in SCHEMAS:
        path = BASE / "templates" / name
        if not path.exists():
            write_rows(path, [])
    dictionary = BASE / "data_dictionary.csv"
    if not dictionary.exists():
        with dictionary.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["file", "column", "unit_or_format", "required", "notes"])
            for name, columns in SCHEMAS.items():
                for column in columns.split(","):
                    unit = column.rsplit("_", 1)[-1] if "_" in column else "see source"
                    writer.writerow([name, column, unit, "yes", "blank allowed only when source marks a missing measurement"])


def weather_1991():
    start = datetime(1991, 1, 1, tzinfo=timezone.utc)
    for month in range(1, 13):
        path = MET / f"ED_MET_1991{start.replace(month=month).strftime('%b').upper()}.h5"
        if not path.is_file():
            raise FileNotFoundError(f"Missing meteorology: {path}")
        with h5py.File(path) as handle:
            keys = ("tmp", "prate", "nbdsf", "nddsf", "vbdsf", "vddsf")
            arrays = {key: handle[key][()].reshape(-1) for key in keys}
            count = len(arrays["tmp"])
            if any(len(value) != count for value in arrays.values()):
                raise ValueError(f"Inconsistent forcing lengths in {path}")
            for hour in range(count):
                yield datetime(1991, month, 1, tzinfo=timezone.utc) + timedelta(hours=hour), {key: float(value[hour]) for key, value in arrays.items()}


def prepare_demo():
    make_templates()
    destination = BASE / "synthetic"
    destination.mkdir(parents=True, exist_ok=True)
    marker = destination / "MODE.json"
    marker.write_text(json.dumps({"mode": "synthetic", "seed": 4107, "forcing": "projects/fla/scratch/met/ED_MET_1991*.h5", "description": "Illustrative workflow test, not observations"}, indent=2) + "\n")
    rng = random.Random(4107)
    write_rows(destination / "catchment_metadata.csv", [{"catchment_id": "demo100", "catchment_name": "Synthetic boreal catchment", "latitude": 64.09, "longitude": 19.70, "area_ha": 100, "elevation_m": 150, "crs": "EPSG:4326"}])
    species = ["Norway spruce", "Scots pine", "Silver birch", "Norway spruce"]
    ages = [25, 45, 70, 95]
    stands = []
    inventory = []
    biomass = []
    soils = []
    soil_cn = []
    for index in range(4):
        stand = f"S{index + 1}"
        soil = f"soil{index + 1}"
        stands.append({"stand_id": stand, "catchment_id": "demo100", "area_ha": 25,
                       "stand_age": ages[index], "establishment_year": 1991 - ages[index],
                       "dominant_species": species[index], "soil_unit_id": soil,
                       "management_type": "illustrative", "observation_year": 1991})
        plot = f"P{index + 1}"
        for size in range(3):
            dbh = 8 + 5 * size + 2 * index
            density = [900, 450, 180][size] - 25 * index
            inventory.append({"plot_id": plot, "stand_id": stand, "tree_id": f"class{size + 1}",
                              "species": species[index], "pft": "UNMAPPED", "dbh_cm": dbh,
                              "height_m": round(1.3 + 0.62 * dbh, 2), "stems_per_ha": density,
                              "plot_area_m2": 1000, "observation_year": 1991})
        # Explicit illustrative dry-mass components; not ED2 allometric estimates.
        stem = 20 + 12 * index
        branch, leaf, root = round(stem * .18, 2), round(stem * .07, 2), round(stem * .28, 2)
        biomass.append({"plot_id": plot, "stand_id": stand, "species": species[index],
                        "observation_year": 1991, "stem_biomass_Mg_ha": stem,
                        "branch_biomass_Mg_ha": branch, "foliage_biomass_Mg_ha": leaf,
                        "root_biomass_Mg_ha": root, "total_biomass_Mg_ha": round(stem + branch + leaf + root, 2)})
        for top, bottom in ((0, 20), (20, 60)):
            sand, clay = 40 + 5 * index, 25 - 2 * index
            bulk = 0.85 + .08 * index + (.12 if top else 0)
            carbon = (35 if top == 0 else 15) + 2 * index
            soils.append({"soil_unit_id": soil, "stand_id": stand, "depth_top_cm": top,
                          "depth_bottom_cm": bottom, "sand_pct": sand, "silt_pct": 100 - sand - clay,
                          "clay_pct": clay, "bulk_density_g_cm3": round(bulk, 3),
                          "organic_matter_pct": 3.5 if top == 0 else 1.5, "ph": 4.7 + .1 * index,
                          "rock_fragment_pct": 5 + 2 * index})
            stock = carbon / 1000 * bulk * 1000 * (bottom - top) / 100 * (1 - (5 + 2 * index) / 100)
            soil_cn.append({"soil_unit_id": soil, "depth_top_cm": top, "depth_bottom_cm": bottom,
                            "soil_carbon_g_kg": carbon, "soil_nitrogen_g_kg": round(carbon / 25, 3),
                            "soil_carbon_stock_kg_m2": round(stock, 4), "observation_year": 1991})
    write_rows(destination / "forest_stands.csv", stands)
    write_rows(destination / "forest_inventory.csv", inventory)
    write_rows(destination / "forest_biomass.csv", biomass)
    write_rows(destination / "soil_properties.csv", soils)
    write_rows(destination / "soil_carbon_nitrogen.csv", soil_cn)
    write_rows(destination / "forest_management.csv", [{"stand_id": "S2", "event_date": "1985-03-01", "event_type": "synthetic_thinning", "harvest_fraction": .2, "removed_basal_area_m2_ha": 4, "removed_biomass_Mg_ha": 10, "target_species": "Scots pine", "notes": "illustrative pre-1991 event"}])
    write_rows(destination / "branch_turnover.csv", [])

    flux_rows, discharge_rows, monitoring_rows = [], [], []
    daily = defaultdict(lambda: {"p": 0.0, "t": 0.0, "count": 0})
    for timestamp, weather in weather_1991():
        temp = weather["tmp"] - 273.15
        light = sum(weather[key] for key in ("nbdsf", "nddsf", "vbdsf", "vddsf"))
        seasonal = max(0.0, math.sin(math.pi * (timestamp.timetuple().tm_yday - 75) / 235))
        gpp = min(18.0, .027 * light * seasonal * max(.0, min(1.0, (temp + 5) / 20)))
        reco = 1.0 * math.exp(.065 * max(-25, min(30, temp)))
        nee = reco - gpp  # Positive is carbon release to atmosphere.
        le = max(0.0, min(light * .6, gpp * 11))
        h = max(0.0, light * .38 - le * .25)
        missing = rng.random() < .03
        flux_rows.append({"timestamp_start": timestamp.isoformat(), "timestamp_end": (timestamp + timedelta(hours=1)).isoformat(),
                          "NEE_umol_CO2_m2_s": "" if missing else round(nee, 4),
                          "GPP_umol_CO2_m2_s": "" if missing else round(gpp, 4),
                          "RECO_umol_CO2_m2_s": "" if missing else round(reco, 4),
                          "LE_W_m2": "" if missing else round(le, 2), "H_W_m2": "" if missing else round(h, 2),
                          "air_temperature_C": round(temp, 3), "VPD_kPa": "", "SW_IN_W_m2": round(light, 2),
                          "precipitation_mm": round(weather["prate"] * 3600, 5),
                          "quality_flag": "missing" if missing else "synthetic", "data_origin": "synthetic_from_1991_forcing"})
        key = timestamp.date().isoformat()
        daily[key]["p"] += weather["prate"] * 3600
        daily[key]["t"] += temp
        daily[key]["count"] += 1
    write_rows(destination / "eddy_flux.csv", flux_rows)

    snow, soil_water, baseflow = 0.0, 100.0, 0.0  # all storages in mm over the 100 ha area
    for date, weather in sorted(daily.items()):
        temp = weather["t"] / weather["count"]
        rain = weather["p"] if temp > 0 else 0.0
        snow += weather["p"] if temp <= 0 else 0.0
        melt = min(snow, max(0.0, temp) * 2.0)
        snow -= melt
        incoming = rain + melt
        evap = min(soil_water + incoming, max(0.0, temp + 2) * .06)
        soil_water += incoming - evap
        fast = max(0.0, soil_water - 160.0) * .35
        soil_water -= fast
        recharge = max(0.0, soil_water - 80.0) * .015
        soil_water -= recharge
        baseflow += recharge
        slow = baseflow * .025
        baseflow -= slow
        discharge = (fast + slow) * 1_000_000 / 1000 / 86400  # 100 ha = 1,000,000 m2
        missing = rng.random() < .02
        discharge_rows.append({"datetime": date, "catchment_id": "demo100",
                               "discharge_m3_s": "" if missing else round(discharge, 7),
                               "quality_flag": "missing" if missing else "synthetic"})
        for index in range(4):
            monitoring_rows.append({"datetime": date, "soil_unit_id": f"soil{index + 1}", "depth_cm": 20,
                                    "soil_moisture_m3_m3": round(min(.55, soil_water / 400 + .01 * index), 4),
                                    "soil_temperature_C": round(temp * .45, 3), "quality_flag": "synthetic"})
    write_rows(destination / "catchment_discharge.csv", discharge_rows)
    write_rows(destination / "soil_monitoring.csv", monitoring_rows)
    (destination / "README.md").write_text("# Synthetic demonstration observations\n\nGenerated deterministically from the local 1991 forcing by `scripts/observations.py`. These are **not measurements** and must not be used to claim catchment calibration or validation. Inventory PFT values remain `UNMAPPED` until species-to-PFT choices are verified against ED2 source and site observations. Positive NEE means CO2 release. Discharge uses a water-conserving conceptual snow/soil/baseflow store; it is not ED2 routing. Soil carbon stocks use concentration × bulk density × thickness × (1 − rock fraction). VPD is blank because specific humidity alone is insufficient without a checked conversion.\n")
    validate("synthetic")
    print(f"Created synthetic demonstration in {destination}; 1991 hourly flux and daily discharge")


def validate(mode: str):
    if mode not in MODES:
        raise ValueError(f"Unknown data mode {mode}")
    folder = BASE / mode
    marker = folder / "MODE.json"
    if not marker.exists() or json.loads(marker.read_text()).get("mode") != mode:
        raise ValueError(f"{folder}: missing or mismatched MODE.json; refusing mode mixing")
    rows = {name: read_rows(folder / name) for name in SCHEMAS}
    if not rows["catchment_metadata.csv"]:
        raise ValueError(f"{mode}: no catchment metadata")
    catchment = rows["catchment_metadata.csv"][0]
    area = float(catchment["area_ha"])
    stands = rows["forest_stands.csv"]
    if not math.isclose(sum(float(s["area_ha"]) for s in stands), area, rel_tol=1e-6):
        raise ValueError("Stand areas do not sum to catchment area")
    stand_ids = {row["stand_id"] for row in stands}
    if len(stand_ids) != len(stands):
        raise ValueError("Duplicate stand IDs")
    for row in rows["forest_inventory.csv"]:
        if row["stand_id"] not in stand_ids or float(row["dbh_cm"]) <= 0 or float(row["stems_per_ha"]) < 0 or float(row["plot_area_m2"]) <= 0:
            raise ValueError(f"Invalid inventory row: {row}")
        if mode != "synthetic" and row["pft"] == "UNMAPPED":
            raise ValueError("Real or external inventory requires verified PFT mapping")
    for row in rows["soil_properties.csv"]:
        texture = sum(float(row[key]) for key in ("sand_pct", "silt_pct", "clay_pct"))
        if not math.isclose(texture, 100, abs_tol=.01) or float(row["depth_bottom_cm"]) <= float(row["depth_top_cm"]):
            raise ValueError(f"Invalid soil layer: {row}")
    for row in rows["forest_biomass.csv"]:
        components = sum(float(row[key]) for key in ("stem_biomass_Mg_ha", "branch_biomass_Mg_ha", "foliage_biomass_Mg_ha", "root_biomass_Mg_ha"))
        if not math.isclose(components, float(row["total_biomass_Mg_ha"]), abs_tol=.02):
            raise ValueError(f"Biomass components do not sum: {row}")
    print(f"Validated {mode} dataset: {len(stands)} stands, {len(rows['forest_inventory.csv'])} inventory classes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("templates", "prepare-demo", "validate"))
    parser.add_argument("--mode", choices=MODES, default="synthetic")
    arguments = parser.parse_args()
    if arguments.command == "templates":
        make_templates()
    elif arguments.command == "prepare-demo":
        prepare_demo()
    else:
        validate(arguments.mode)
