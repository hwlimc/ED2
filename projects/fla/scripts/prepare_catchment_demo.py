#!/usr/bin/env python3
"""Create labelled synthetic observations and ED2.2 staged catchment inputs."""
import csv
import math
import random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "projects/fla/data/synthetic/catchment_100ha"
TEMPLATES = ROOT / "projects/fla/data/observation_templates"
SEED = 64101991

SCHEMAS = {
    "catchment_metadata": "catchment_id,catchment_name,latitude,longitude,area_ha,elevation_m,crs,data_mode",
    "forest_stands": "stand_id,catchment_id,area_ha,stand_age,establishment_year,dominant_species,soil_unit_id,management_type,observation_year,data_mode",
    "forest_inventory": "plot_id,stand_id,tree_id,species,pft,dbh_cm,height_m,stems_per_ha,plot_area_m2,observation_year,record_type,data_mode",
    "forest_biomass": "plot_id,stand_id,species,observation_year,stem_biomass_Mg_ha,branch_biomass_Mg_ha,foliage_biomass_Mg_ha,root_biomass_Mg_ha,total_biomass_Mg_ha,carbon_fraction,data_mode",
    "soil_properties": "soil_unit_id,stand_id,depth_top_cm,depth_bottom_cm,sand_pct,silt_pct,clay_pct,bulk_density_g_cm3,organic_matter_pct,ph,rock_fragment_pct,data_mode",
    "soil_carbon_nitrogen": "soil_unit_id,depth_top_cm,depth_bottom_cm,soil_carbon_g_kg,soil_nitrogen_g_kg,soil_carbon_stock_kg_m2,observation_year,data_mode",
    "eddy_flux": "timestamp_start,timestamp_end,NEE_umol_CO2_m2_s,GPP_umol_CO2_m2_s,RECO_umol_CO2_m2_s,LE_W_m2,H_W_m2,air_temperature_C,VPD_kPa,SW_IN_W_m2,precipitation_mm,quality_flag,data_origin,data_mode",
    "catchment_discharge": "datetime,catchment_id,discharge_m3_s,quality_flag,data_origin,data_mode",
    "soil_monitoring": "datetime,soil_unit_id,depth_cm,soil_moisture_m3_m3,soil_temperature_C,quality_flag,data_origin,data_mode",
    "forest_management": "stand_id,event_date,event_type,harvest_fraction,removed_basal_area_m2_ha,removed_biomass_Mg_ha,target_species,notes,data_mode",
    "branch_turnover": "plot_id,stand_id,species,observation_year,dbh_cm,tree_height_m,branch_biomass_kg_tree,branch_litterfall_kg_C_ha_year,branch_turnover_rate,measurement_method,data_mode",
}

STANDS = [
    # id, area ha, age in 1991, species mixture, soil sand/clay, depth m, density multiplier
    ("S01", 30.0, 85, [("Picea abies", 8, 0.75), ("Betula spp.", 9, 0.25)], 36, 27, 2.2, 1.0),
    ("S02", 25.0, 60, [("Pinus sylvestris", 6, 0.80), ("Betula spp.", 9, 0.20)], 68, 12, 3.0, 0.8),
    ("S03", 25.0, 25, [("Picea abies", 8, 0.60), ("Pinus sylvestris", 6, 0.40)], 49, 21, 2.6, 1.4),
    ("S04", 20.0, 45, [("Betula spp.", 9, 0.55), ("Picea abies", 8, 0.45)], 31, 32, 1.8, 0.9),
]


def write_rows(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise SystemExit(f"Refusing to overwrite {path}")
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def main():
    random = __import__("random").Random(SEED)
    TEMPLATES.mkdir(parents=True, exist_ok=True)
    for name, header in SCHEMAS.items():
        target = TEMPLATES / f"{name}.csv"
        if not target.exists():
            target.write_text(header + "\n")
    if not math.isclose(sum(s[1] for s in STANDS), 100.0):
        raise ValueError("Stand areas must sum to 100 ha")
    observed = defaultdict(list)
    staged = defaultdict(list)
    observed["catchment_metadata"].append(dict(catchment_id="DEMO100", catchment_name="Synthetic boreal demonstration", latitude=64.1667, longitude=19.75, area_ha=100, elevation_m=250, crs="EPSG:4326", data_mode="synthetic"))
    for sid, area, age, mixture, sand, clay, depth, density_factor in STANDS:
        soil_id = f"SOIL_{sid}"
        observed["forest_stands"].append(dict(stand_id=sid, catchment_id="DEMO100", area_ha=area, stand_age=age, establishment_year=1991-age, dominant_species=mixture[0][0], soil_unit_id=soil_id, management_type="illustrative_none", observation_year=1991, data_mode="synthetic"))
        bulk = 0.95 if sid == "S04" else 1.18
        observed["soil_properties"].append(dict(soil_unit_id=soil_id, stand_id=sid, depth_top_cm=0, depth_bottom_cm=30, sand_pct=sand, silt_pct=100-sand-clay, clay_pct=clay, bulk_density_g_cm3=bulk, organic_matter_pct=9 if sid == "S04" else 5, ph=4.5, rock_fragment_pct=4, data_mode="synthetic"))
        site = f"demo_{sid.lower()}"
        patch = f"patch_{sid.lower()}"
        staged["ed22_sites"].append(dict(sname=site, area=area/100, depth=depth, nscol=21, ntext=5, sand=sand/100, clay=clay/100, slsoc=0.035 if sid == "S04" else 0.022, slph=4.5, slcec=0.12, sldbd=bulk*1000, elevation=245, slope=2, aspect=180, tci=1.2 if sid == "S04" else 0.4, moist_f=0.8, moist_w=0.8))
        staged["ed22_patches"].append(dict(time=1991, sname=site, pname=patch, dtype=2, age=age, area=1.0, fgc=0.2, fsc=0.3, stgc=1.0, stgl=0.25, stsc=2.0, stsl=0.5, msc=0, ssc=5.0, psc=0, fsn=0.01, msn=0.001, dummy1=0, dummy2=0, dummy3=0, dummy4=0))
        total_density = (1100 if age < 35 else 650 if age < 70 else 450) * density_factor
        for species, pft, fraction in mixture:
            for class_id, class_weight in enumerate((0.3, 0.45, 0.25), 1):
                dbh = max(3.0, (5 + age * 0.22) * (0.55 + class_id * 0.32) * random.uniform(0.94, 1.06))
                height = min(32.0, 1.3 + 0.7 * dbh)
                density = total_density * fraction * class_weight
                row = dict(plot_id=f"P_{sid}", stand_id=sid, tree_id=f"{sid}_{pft}_{class_id}", species=species, pft=pft, dbh_cm=round(dbh, 3), height_m=round(height, 3), stems_per_ha=round(density, 3), plot_area_m2=1000, observation_year=1991, record_type="grouped_density", data_mode="synthetic")
                observed["forest_inventory"].append(row)
                staged["ed22_cohorts"].append(dict(time=1991, sname=site, pname=patch, cname=row["tree_id"], dbh=row["dbh_cm"], height=row["height_m"], pft=pft, nplant=round(density/10000, 8), bdead=0, balive=0, dummy1=0, dummy2=0))
    observed["forest_inventory"] = sorted(observed["forest_inventory"], key=lambda r: r["tree_id"])
    staged["domain"].append(dict(run_name="synthetic_catchment_100ha", mode="point", start_time="1991-01-01T00:00:00Z", end_time="1991-01-03T00:00:00Z", grid_type=1, n_ed_region=0, grid_res=1, lat_min=64.1667, lat_max=64.1667, lon_min=19.75, lon_max=19.75, n_poi=1, poi_lat=64.1667, poi_lon=19.75, poi_res=1, met_prefix="ED_MET_"))
    for name, rows in observed.items():
        write_rows(BASE / "observations" / f"{name}.csv", SCHEMAS[name].split(","), rows)
    for name, rows in staged.items():
        write_rows(BASE / "staging" / f"{name}.csv", list(rows[0]), rows)
    # Validate that density conversion and spatial fractions are internally consistent.
    assert math.isclose(sum(float(r["area"]) for r in staged["ed22_sites"]), 1.0)
    for obs, native in zip(observed["forest_inventory"], sorted(staged["ed22_cohorts"], key=lambda r: r["cname"])):
        assert math.isclose(float(obs["stems_per_ha"]), float(native["nplant"])*10000, abs_tol=0.001)
    print(f"Created synthetic catchment in {BASE}: 4 sites, 4 patches, {len(staged['ed22_cohorts'])} cohorts, 100 ha")


if __name__ == "__main__":
    main()
