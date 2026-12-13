#!/usr/bin/env python3
"""Validate the synthetic catchment's observation and ED2 staging contracts."""
import csv
import math
import sys
from collections import defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "data/synthetic/catchment_100ha"


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def validate(base):
    obs = base / "observations"
    stage = base / "staging"
    catchment = read(obs / "catchment_metadata.csv")
    stands = read(obs / "forest_stands.csv")
    inventory = read(obs / "forest_inventory.csv")
    soils = read(obs / "soil_properties.csv")
    sites = read(stage / "ed22_sites.csv")
    patches = read(stage / "ed22_patches.csv")
    cohorts = read(stage / "ed22_cohorts.csv")
    if len(catchment) != 1 or not stands or not inventory:
        raise ValueError("Exactly one catchment and nonempty stands/inventory required")
    for rows in (catchment, stands, inventory, soils):
        if any(row["data_mode"] != "synthetic" for row in rows):
            raise ValueError("Observation mode mixing detected")
    area = float(catchment[0]["area_ha"])
    if not math.isclose(sum(float(s["area_ha"]) for s in stands), area, abs_tol=1e-8):
        raise ValueError("Stand areas do not sum to catchment area")
    if not math.isclose(sum(float(s["area"]) for s in sites), 1.0, abs_tol=1e-8):
        raise ValueError("ED2 site fractions do not sum to one")
    site_names = {s["sname"] for s in sites}
    patch_names = {(p["sname"], p["pname"]) for p in patches}
    if len(site_names) != len(sites) or len(patch_names) != len(patches):
        raise ValueError("Duplicate sites or patches")
    for p in patches:
        if p["sname"] not in site_names:
            raise ValueError("Patch without site")
    for site in site_names:
        if not math.isclose(sum(float(p["area"]) for p in patches if p["sname"] == site), 1.0, abs_tol=1e-8):
            raise ValueError(f"Patch fractions invalid for {site}")
    for c in cohorts:
        if (c["sname"], c["pname"]) not in patch_names:
            raise ValueError("Cohort without patch")
        if int(c["pft"]) not in (6, 8, 9) or float(c["dbh"]) <= 0 or float(c["nplant"]) <= 0:
            raise ValueError("Invalid PFT, DBH, or density")
    native = {c["cname"]: c for c in cohorts}
    if len(native) != len(cohorts) or len(native) != len(inventory):
        raise ValueError("Inventory and ED2 cohorts not one to one")
    stand_ids = {s["stand_id"] for s in stands}
    basal_area = defaultdict(float)
    for tree in inventory:
        sid = tree["stand_id"]
        if sid not in stand_ids or int(tree["observation_year"]) != 1991:
            raise ValueError("Unknown stand or observation year")
        dbh = float(tree["dbh_cm"])
        density = float(tree["stems_per_ha"])
        if not (dbh > 0 and density > 0 and float(tree["plot_area_m2"]) > 0):
            raise ValueError("Invalid inventory tree measurements")
        cohort = native[tree["tree_id"]]
        if not math.isclose(density / 10000, float(cohort["nplant"]), abs_tol=1e-7):
            raise ValueError("Density conversion mismatch")
        basal_area[sid] += math.pi * (dbh / 200) ** 2 * density
    for soil in soils:
        texture = sum(float(soil[x]) for x in ("sand_pct", "silt_pct", "clay_pct"))
        if not math.isclose(texture, 100, abs_tol=1e-8):
            raise ValueError("Soil texture does not sum to 100%")
        if float(soil["depth_bottom_cm"]) <= float(soil["depth_top_cm"]):
            raise ValueError("Soil layer depth invalid")
    flux_path = obs / "eddy_flux.csv"
    if flux_path.exists():
        flux = read(flux_path)
        discharge = read(obs / "catchment_discharge.csv")
        balance = read(obs / "synthetic_water_balance.csv")
        if len(flux) != 8760 or len(discharge) != 365 or len(balance) != 365:
            raise ValueError("Synthetic time-series temporal coverage incomplete")
        for row in flux:
            if row["data_mode"] != "synthetic" or row["data_origin"] != "synthetic_weather_driven":
                raise ValueError("Synthetic flux provenance mismatch")
            if row["quality_flag"] == "0":
                residual = float(row["NEE_umol_CO2_m2_s"]) - float(row["RECO_umol_CO2_m2_s"]) + float(row["GPP_umol_CO2_m2_s"])
                if abs(residual) > 2e-5:
                    raise ValueError("NEE sign convention or carbon flux arithmetic invalid")
            elif row["NEE_umol_CO2_m2_s"]:
                raise ValueError("Flagged flux observation should be missing")
        for row in balance:
            if abs(float(row["residual_mm"])) > 1e-8:
                raise ValueError("Synthetic daily water balance failed")
    print(f"Validated {area:g} ha, {len(stands)} stands, {len(cohorts)} input cohorts")
    for sid, value in sorted(basal_area.items()):
        print(f"{sid}: basal area {value:.2f} m2/ha")


if __name__ == "__main__":
    validate(Path(sys.argv[1]) if len(sys.argv) > 1 else BASE)
