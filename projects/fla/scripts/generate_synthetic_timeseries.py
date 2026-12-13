#!/usr/bin/env python3
"""Generate independent weather-driven synthetic 1991 flux and water observations."""
import csv
import datetime as dt
import math
import random
from pathlib import Path

import h5py
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
MET = ROOT / "projects/fla/scratch/met"
OUT = ROOT / "projects/fla/data/synthetic/catchment_100ha/observations"
SEED = 64101992
AREA_M2 = 100 * 10000


def write(path, fields, rows):
    if path.exists():
        raise SystemExit(f"Refusing to overwrite {path}")
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    rng = random.Random(SEED)
    values = {key: [] for key in ("tmp", "prate", "nbdsf", "nddsf", "vbdsf", "vddsf")}
    for month in range(1, 13):
        path = MET / f"ED_MET_1991{dt.date(1991, month, 1):%b}".upper()
        path = path.with_suffix(".h5")
        with h5py.File(path) as handle:
            for key in values:
                values[key].extend(np.asarray(handle[key][()]).reshape(-1).tolist())
    if any(len(v) != 8760 for v in values.values()):
        raise ValueError("Expected complete hourly 1991 forcing")
    flux_rows, discharge_rows, soil_rows, balance_rows = [], [], [], []
    snow, soil, groundwater = 0.0, 80.0, 20.0  # mm water equivalent
    precipitation_sum = evap_sum = discharge_sum = 0.0
    initial_storage = snow + soil + groundwater
    day_p = day_e = day_q = 0.0
    day_storage_before = initial_storage
    for hour in range(8760):
        start = dt.datetime(1991, 1, 1, tzinfo=dt.timezone.utc) + dt.timedelta(hours=hour)
        end = start + dt.timedelta(hours=1)
        temperature = float(values["tmp"][hour]) - 273.15
        rain_snow = max(0.0, float(values["prate"][hour]) * 3600.0)  # kg m-2 s-1 -> mm h-1
        shortwave = max(0.0, sum(float(values[k][hour]) for k in ("nbdsf", "nddsf", "vbdsf", "vddsf")))
        light = shortwave / (shortwave + 140.0)
        thermal = max(0.0, min(1.0, (temperature + 5.0) / 22.0))
        gpp = 18.0 * light * thermal  # synthetic µmol CO2 m-2 s-1
        reco = 2.2 * (2.0 ** ((temperature - 10.0) / 10.0))
        nee = reco - gpp  # positive to atmosphere
        potential_et = max(0.0, min(0.22, shortwave * 0.00055 * thermal))  # mm h-1
        before = snow + soil + groundwater
        if temperature < 0:
            snow += rain_snow
            liquid = 0.0
        else:
            melt = min(snow, 0.16 * temperature)
            snow -= melt
            liquid = rain_snow + melt
        soil += liquid
        evap = min(soil, potential_et)
        soil -= evap
        percolation = min(soil, max(0.0, soil - 100.0) * 0.02)
        soil -= percolation
        fastflow = max(0.0, soil - 150.0)
        soil -= fastflow
        groundwater += percolation
        baseflow = min(groundwater, groundwater * 0.002)
        groundwater -= baseflow
        flow_mm = fastflow + baseflow
        after = snow + soil + groundwater
        if not math.isclose(before + rain_snow - evap - flow_mm, after, abs_tol=1e-9):
            raise AssertionError("Hourly synthetic water balance failed")
        precipitation_sum += rain_snow
        evap_sum += evap
        discharge_sum += flow_mm
        day_p += rain_snow
        day_e += evap
        day_q += flow_mm
        flag = 1 if rng.random() < 0.035 else 0
        flux_rows.append(dict(timestamp_start=start.isoformat(), timestamp_end=end.isoformat(), NEE_umol_CO2_m2_s="" if flag else round(nee, 5), GPP_umol_CO2_m2_s="" if flag else round(gpp, 5), RECO_umol_CO2_m2_s="" if flag else round(reco, 5), LE_W_m2="" if flag else round(evap * 2.45e6 / 3600, 3), H_W_m2="" if flag else round(max(0.0, shortwave * 0.42 - evap * 2.45e6 / 3600), 3), air_temperature_C=round(temperature, 3), VPD_kPa="", SW_IN_W_m2=round(shortwave, 3), precipitation_mm=round(rain_snow, 5), quality_flag=flag, data_origin="synthetic_weather_driven", data_mode="synthetic"))
        if hour % 24 == 23:
            date = start.date()
            discharge_flag = 1 if rng.random() < 0.025 else 0
            soil_flag = 1 if rng.random() < 0.025 else 0
            discharge_rows.append(dict(datetime=end.isoformat(), catchment_id="DEMO100", discharge_m3_s="" if discharge_flag else round(day_q * AREA_M2 / 1000 / 86400, 7), quality_flag=discharge_flag, data_origin="synthetic_bucket", data_mode="synthetic"))
            soil_rows.append(dict(datetime=end.isoformat(), soil_unit_id="SOIL_S01", depth_cm=10, soil_moisture_m3_m3="" if soil_flag else round(0.45 * soil / 150, 5), soil_temperature_C="" if soil_flag else round(temperature * 0.4, 3), quality_flag=soil_flag, data_origin="synthetic_bucket", data_mode="synthetic"))
            balance_rows.append(dict(date=date.isoformat(), precipitation_mm=round(day_p, 9), evapotranspiration_mm=round(day_e, 9), discharge_mm=round(day_q, 9), storage_start_mm=round(day_storage_before, 9), storage_end_mm=round(after, 9), residual_mm=round(day_storage_before + day_p - day_e - day_q - after, 12)))
            day_p = day_e = day_q = 0.0
            day_storage_before = after
    if not math.isclose(initial_storage + precipitation_sum - evap_sum - discharge_sum, snow + soil + groundwater, abs_tol=1e-7):
        raise AssertionError("Annual synthetic water balance failed")
    write(OUT / "eddy_flux.csv", list(flux_rows[0]), flux_rows)
    write(OUT / "catchment_discharge.csv", list(discharge_rows[0]), discharge_rows)
    write(OUT / "soil_monitoring.csv", list(soil_rows[0]), soil_rows)
    write(OUT / "synthetic_water_balance.csv", list(balance_rows[0]), balance_rows)
    print(f"Generated 8760 hourly flux and 365 daily hydrology records; annual water balance residual < 1e-7 mm")


if __name__ == "__main__":
    main()
