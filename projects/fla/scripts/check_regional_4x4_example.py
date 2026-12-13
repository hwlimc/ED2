#!/usr/bin/env python3
"""Summarize what the synthetic 4x4 ED2 pilot initialized and what remains unverified."""

from __future__ import annotations

import csv
import math
from datetime import datetime
from pathlib import Path

import h5py
import numpy as np


ROOT = Path(__file__).resolve().parents[3]
STAGING = ROOT / "projects/fla/data/synthetic/initial_conditions_1991/regional_4x4"
RUN = ROOT / "projects/fla/scratch/outputs/initial-conditions-region-4x4"
START = RUN / "history-S-1991-01-01-000000-g01.h5"
END = RUN / "history-S-1991-01-02-000000-g01.h5"
REPORT = STAGING / "INPUT_DIAGNOSTICS.md"


def rows(name: str) -> list[dict[str, str]]:
    with (STAGING / name).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def near(actual: float, expected: float) -> bool:
    return math.isclose(actual, expected, rel_tol=1e-5, abs_tol=1e-5)


def main() -> None:
    cells = rows("cells.csv")
    sites = rows("ed22_sites.csv")
    patches = rows("ed22_patches.csv")
    cohorts = rows("ed22_cohorts.csv")
    if not START.is_file() or not END.is_file():
        raise SystemExit("Run the regional one-day ED2 pilot before checking its output")
    if len(cells) != 16 or len(sites) != 16 or len(patches) != 16 or len(cohorts) != 32:
        raise SystemExit("This example check expects 16 cells, 16 sites, 16 patches, 32 input cohorts")

    patch_by_cell = {row["cell_id"]: row for row in patches}
    cohorts_by_cell: dict[str, list[dict[str, str]]] = {}
    for row in cohorts:
        cohorts_by_cell.setdefault(row["cell_id"], []).append(row)

    checks: list[str] = []
    table: list[str] = []
    with h5py.File(START) as initial, h5py.File(END) as final:
        n_poly = int(initial["NPOLYGONS_GLOBAL"][0])
        n_site = int(initial["NSITES_GLOBAL"][0])
        n_patch = int(initial["NPATCHES_GLOBAL"][0])
        if (n_poly, n_site, n_patch) != (16, 16, 16):
            raise SystemExit(f"Unexpected ED2 hierarchy: {(n_poly, n_site, n_patch)}")

        numeric_fields = ("TOTAL_AGB", "FAST_GRND_C_PY", "FAST_SOIL_C_PY",
                          "STRUCT_GRND_C_PY", "STRUCT_SOIL_C_PY", "SLOW_SOIL_C_PY",
                          "SOIL_WATER_PA", "SOIL_TEMPK_PA")
        for label, h5 in (("initial", initial), ("one-day", final)):
            for name in numeric_fields:
                if not np.isfinite(h5[name][:]).all():
                    raise SystemExit(f"Non-finite {name} in {label} history file")
        checks.append("PASS: both restart files contain 16 polygons and finite key state variables.")

        used_indices: set[int] = set()
        for cell in cells:
            cell_id = cell["cell_id"]
            latitude = float(cell["latitude"])
            longitude = float(cell["longitude"])
            distances = np.abs(initial["LATITUDE"][:] - latitude) + np.abs(initial["LONGITUDE"][:] - longitude)
            index = int(np.argmin(distances))
            if distances[index] > 0.001 or index in used_indices:
                raise SystemExit(f"Could not uniquely match ED2 polygon to {cell_id}")
            used_indices.add(index)
            patch = patch_by_cell[cell_id]
            comparisons = {
                "DIST_TYPE": float(patch["dtype"]),
                "FAST_GRND_C_PY": float(patch["fgc"]),
                "FAST_SOIL_C_PY": float(patch["fsc"]),
                "STRUCT_GRND_C_PY": float(patch["stgc"]),
                "STRUCT_SOIL_C_PY": float(patch["stsc"]),
                "SLOW_SOIL_C_PY": sum(float(patch[key]) for key in ("msc", "ssc", "psc")),
            }
            for variable, expected in comparisons.items():
                observed = float(initial[variable][index])
                if not near(observed, expected):
                    raise SystemExit(f"{cell_id}: {variable} {observed:g} differs from CSV {expected:g}")

            stems_per_ha = 10000 * sum(float(row["nplant"]) for row in cohorts_by_cell[cell_id])
            agb = float(initial["TOTAL_AGB"][index])
            top_water = float(initial["SOIL_WATER_PA"][index, -1])
            if not (stems_per_ha > 0 and agb > 0 and 0 <= top_water <= 1):
                raise SystemExit(f"{cell_id}: invalid stem density, AGB, or soil water")
            table.append(f"| {cell_id} | {latitude:.3f} | {longitude:.3f} | "
                         f"{stems_per_ha:.0f} | {agb:.2f} | {float(patch['ssc']):.2f} | {top_water:.3f} |")
        checks.append("PASS: all 16 polygons match distinct cell coordinates and their input patch carbon pools.")
        checks.append("PASS: initial aboveground biomass, stem density, and top-layer soil water are positive/finite.")
        model_cohorts = int(initial["NCOHORTS_GLOBAL"][0])
        agb_range = (float(np.min(initial["TOTAL_AGB"][:])), float(np.max(initial["TOTAL_AGB"][:])))
        water_range = (float(np.min(initial["SOIL_WATER_PA"][:])), float(np.max(initial["SOIL_WATER_PA"][:])))

    newest_csv = max((STAGING / name).stat().st_mtime for name in
                     ("cells.csv", "ed22_sites.csv", "ed22_patches.csv", "ed22_cohorts.csv"))
    if newest_csv > START.stat().st_mtime:
        checks.append("STALE: a CSV is newer than the model output; rebuild and rerun before interpreting this report.")

    lines = [
        "# 4×4 example: input and initialization check", "",
        "This checks the synthetic **one-day pilot**. It verifies file-to-polygon mapping and basic numerical state, not scientific realism.", "",
        f"Model initial state: `{START.relative_to(ROOT)}`", "",
        f"Model state after one day: `{END.relative_to(ROOT)}`", "",
        f"Report generated: {datetime.now().astimezone().isoformat(timespec='seconds')}", "",
        "## Checks", "",
        *[f"- {check}" for check in checks], "",
        "## Each polygon at initialization", "",
        "| Cell | Latitude | Longitude | Input stems/ha | ED2 AGB kg C/m² | Input slow C kg C/m² | ED2 top soil water m³/m³ |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        *table, "",
        "## Interpretation", "",
        f"- Initialized ED2 aboveground biomass spans {agb_range[0]:.2f}–{agb_range[1]:.2f} kg C/m². These differences come from invented cohort values, not inventory observations.",
        f"- Soil water spans {water_range[0]:.3f}–{water_range[1]:.3f} m³/m³ at initialization; one common `SLMSTR` profile is used.",
        f"- The CSV has 32 input cohorts; ED2 reports {model_cohorts} cohorts in its initial restart. The reason for this difference has not been diagnosed, so the extra cohorts must not be interpreted as measured trees.",
        "- Every patch currently has `dtype=2`, the ED2.2 forest-plantation category. PFT 8 is a late-conifer class using black-spruce parameters in this source version. Neither choice is validated for the Swedish catchment.",
        "- `height`, `bdead`, and `balive` in the cohort CSV do not set model height or biomass in this mode; ED2 recalculates them from DBH and PFT.",
        "- Regional per-site sand, clay, SOC fraction, pH, CEC, and bulk-density differences in the site CSV are not established as active soil-physics differences in this run. The common ED2IN soil settings and one-cell meteorology remain major limits.",
        "- A one-day successful run cannot establish realistic growth, carbon and water balance, hydrological routing, or agreement with field observations. Those need measured inputs and longer diagnostic simulations.",
        "",
    ]
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {REPORT}")


if __name__ == "__main__":
    main()
