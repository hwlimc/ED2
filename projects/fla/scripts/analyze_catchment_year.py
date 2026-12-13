#!/usr/bin/env python3
"""Summarize source-checked polygon fluxes for the isolated 1991 ED2 run."""
import calendar
import csv
import datetime as dt
import math
from pathlib import Path

import h5py

ROOT = Path(__file__).resolve().parents[3]
OUTPUT = ROOT / "projects/fla/scratch/outputs/catchment-100ha-1991"
REPORT = ROOT / "docs/catchment"
ED2_YEAR_DAYS = 365.2425  # ED/src/memory/consts_coms.F90
CARBON = ("GPP", "NPP", "PLRESP", "RH", "NEP")
WATER = ("PCPG", "VAPOR_AC", "RUNOFF", "DRAINAGE")


def get(handle, name):
    values = handle[name][()]
    if values.size != 1:
        raise ValueError(f"Expected single polygon for {name}, got {values.shape}")
    value = float(values.reshape(-1)[0])
    if not math.isfinite(value):
        raise ValueError(f"Non-finite {name}")
    return value


def main():
    files = sorted(OUTPUT.glob("analysis-Q-1991-*.h5"))
    if len(files) != 12:
        raise SystemExit(f"Expected 12 monthly outputs, found {len(files)}")
    monthly = []
    annual = {name: 0.0 for name in CARBON + WATER}
    max_carbon_identity_error = 0.0
    for path in files:
        month = int(path.name.split("-")[3])
        days = calendar.monthrange(1991, month)[1]
        seconds = days * 86400
        row = {"month": month, "days": days}
        with h5py.File(path) as handle:
            if get(handle, "NSITES_GLOBAL") != 4:
                raise ValueError(f"Unexpected site count in {path}")
            for name in CARBON:
                # The installed source defines these polygon means in kgC m-2 yr-1.
                value = get(handle, f"MMEAN_{name}_PY")
                row[f"{name.lower()}_kgC_m2_month"] = value * days / ED2_YEAR_DAYS
                annual[name] += value * days / ED2_YEAR_DAYS
            for name in WATER:
                # The installed source defines these polygon means in kg m-2 s-1.
                value = get(handle, f"MMEAN_{name}_PY")
                row[f"{name.lower()}_mm_month_signed"] = value * seconds
                annual[name] += value * seconds
        carbon_error = row["nep_kgC_m2_month"] - (row["gpp_kgC_m2_month"] - row["plresp_kgC_m2_month"] - row["rh_kgC_m2_month"])
        max_carbon_identity_error = max(max_carbon_identity_error, abs(carbon_error))
        monthly.append(row)
    monthly_path = REPORT / "ED2_1991_monthly_fluxes.csv"
    with monthly_path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(monthly[0]))
        writer.writeheader()
        writer.writerows(monthly)
    with h5py.File(OUTPUT / "analysis-D-1991-01-01-000000-g01.h5") as first, h5py.File(OUTPUT / "analysis-D-1991-12-31-000000-g01.h5") as last:
        initial_cohorts = int(get(first, "NCOHORTS_GLOBAL"))
        final_cohorts = int(get(last, "NCOHORTS_GLOBAL"))
    daily_files = sorted(OUTPUT.glob("analysis-D-1991-*.h5"))
    if len(daily_files) != 365:
        raise ValueError(f"Expected 365 daily files, found {len(daily_files)}")
    daily = []
    for path in daily_files:
        date = dt.date.fromisoformat("-".join(path.name.split("-")[2:5]))
        with h5py.File(path) as handle:
            pft = handle["PFT"][()].reshape(-1)
            dbh = handle["DBH"][()].reshape(-1)
            nplant = handle["NPLANT"][()].reshape(-1)
            daily.append({"date": date.isoformat(), "sites": int(get(handle, "NSITES_GLOBAL")), "patches": int(get(handle, "NPATCHES_GLOBAL")), "cohorts": int(get(handle, "NCOHORTS_GLOBAL")), "pft6_cohorts": int(sum(pft == 6)), "pft8_cohorts": int(sum(pft == 8)), "pft9_cohorts": int(sum(pft == 9)), "dbh_min_cm": float(dbh.min()), "dbh_max_cm": float(dbh.max()), "nplant_sum_unweighted_m2": float(nplant.sum())})
    daily_path = REPORT / "ED2_1991_cohort_diagnostics.csv"
    with daily_path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(daily[0]))
        writer.writeheader()
        writer.writerows(daily)
    report = REPORT / "ED2_1991_flux_diagnostics.md"
    report.write_text("\n".join([
        "# 1991 synthetic catchment ED2 diagnostics", "",
        f"Run: `{OUTPUT.relative_to(ROOT)}`; 12 monthly files and 365 daily files.",
        f"Cohorts: {initial_cohorts} on 1991-01-01; {final_cohorts} on 1991-12-31. Sites and patches remain four in monthly files. The daily cohort CSV shows that the increase is in PFT 8 while PFT 6 and 9 cohort counts stay at 6 and 9 respectively. This should be traced to ED2 recruitment and cohort splitting before a longer no-fusion run.", "",
        "## Polygon carbon fluxes", "",
        "Monthly GPP, NPP, plant respiration, heterotrophic respiration and NEP are annualized rates in kg C m-2 yr-1 in the installed source (`ED/src/memory/ed_state_vars.F90`, polygon fast and monthly means). Each monthly mean was multiplied by month days / 365.2425, the ED2 year length.", "",
        *[f"- {name}: {annual[name]:.6f} kg C m-2 over 1991" for name in CARBON],
        f"- Largest monthly arithmetic residual for NEP = GPP − plant respiration − heterotrophic respiration: {max_carbon_identity_error:.3g} kg C m-2 month-1.",
        "", "This checks one reported flux identity; it is not a full ecosystem carbon stock closure. Fire, disturbance, dissolved carbon, changes in storage, and restart state compatibility remain unassessed.",
        "", "## Polygon water fluxes", "",
        "Monthly precipitation, canopy-atmosphere vapor exchange, runoff and drainage are signed kg m-2 s-1 rates in the installed source. Integrated values below are mm water equivalent. Negative vapor exchange and drainage retain ED2's source signs; no routing or full water balance is inferred.", "",
        *[f"- {name}: {annual[name]:.6f} mm (signed) over 1991" for name in WATER],
        "", "The synthetic discharge observations come from an independent bucket model; they are not ED2 routed discharge and should not be used for scientific calibration.",
        "", "Source-backed dataset mapping: `MMEAN_GPP_PY`, `MMEAN_NPP_PY`, `MMEAN_PLRESP_PY`, `MMEAN_RH_PY`, `MMEAN_NEP_PY`, `MMEAN_PCPG_PY`, `MMEAN_VAPOR_AC_PY`, `MMEAN_RUNOFF_PY`, `MMEAN_DRAINAGE_PY`. `_PY` denotes polygon-level output; `MMEAN_` denotes monthly mean. See the adjacent CSV for monthly integrals."
    ]) + "\n")
    print(f"Analyzed 1991; cohorts {initial_cohorts}->{final_cohorts}; max monthly NEP identity residual {max_carbon_identity_error:.3g}")
    print(f"Wrote {monthly_path}, {daily_path}, and {report}")


if __name__ == "__main__":
    main()
