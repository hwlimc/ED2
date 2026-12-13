#!/usr/bin/env python3
"""Read-only inventory of existing FLA ED2 HDF5 outputs."""
import csv
import glob
import math
from collections import defaultdict
from pathlib import Path

import h5py
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUTPUT = ROOT / "projects/fla/scratch/outputs/spinup-svb-1991-2020/init"
REPORT = ROOT / "docs/catchment"

# Definitions checked against the installed ED2 source. Monthly and daily means
# share the fast-mean units per ed_state_vars.F90; do not extend this mapping by
# guessing from names.
KNOWN = {
    "GPP": ("Gross primary productivity", "kg C m-2 yr-1", 2936),
    "NPP": ("Net primary productivity", "kg C m-2 yr-1", 2937),
    "PLRESP": ("Plant respiration", "kg C m-2 yr-1", 2953),
    "RH": ("Heterotrophic respiration", "kg C m-2 yr-1", 3001),
    "NEP": ("Net ecosystem productivity", "kg C m-2 yr-1", 3009),
    "PCPG": ("Precipitation rate", "kg m-2 s-1", 3087),
    "VAPOR_AC": ("Water flux from atmosphere to canopy air space; signed", "kg m-2 s-1", 3059),
    "RUNOFF": ("Water runoff rate; signed", "kg m-2 s-1", 3063),
    "DRAINAGE": ("Water drainage rate; signed", "kg m-2 s-1", 3064),
}
COHORT_KNOWN = {
    "PFT": ("Plant functional type identifier", "dimensionless", 105),
    "NPLANT": ("Plant population density", "plants m-2", 130),
    "DBH": ("Diameter at breast height", "cm", 182),
}


def scalar(handle, name):
    if name not in handle:
        return ""
    values = np.asarray(handle[name][()]).reshape(-1)
    return int(values[0]) if len(values) else ""


def main():
    REPORT.mkdir(parents=True, exist_ok=True)
    files = sorted(OUTPUT.glob("*.h5"))
    if not files:
        raise SystemExit(f"No HDF5 outputs in {OUTPUT}")
    by_type = defaultdict(list)
    for path in files:
        by_type[path.name.split("-")[1]].append(path)

    inventory = REPORT / "ED2_variable_inventory.csv"
    with inventory.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["file_type", "dataset", "dtype", "shape", "dimension_order", "units_metadata", "min_sample", "max_sample", "missing_sample", "sample_file", "scientific_definition", "source_location", "verification_status"])
        for kind, paths in sorted(by_type.items()):
            path = paths[0]
            with h5py.File(path) as handle:
                def visit(name, item):
                    if not isinstance(item, h5py.Dataset):
                        return
                    attrs = {key.lower(): str(value) for key, value in item.attrs.items()}
                    minimum = maximum = missing = ""
                    if item.size and item.dtype.kind in "iuf" and item.size < 1000000:
                        data = np.asarray(item[()]).astype(float).reshape(-1)
                        finite = data[np.isfinite(data)]
                        if finite.size:
                            minimum, maximum = float(finite.min()), float(finite.max())
                        missing = int(data.size - finite.size)
                    definition, units, source, order, verification = "unverified", attrs.get("units", ""), "unverified", "unverified", "sample only; source review required"
                    if name in COHORT_KNOWN:
                        definition, units, line = COHORT_KNOWN[name]
                        source = f"ED/src/memory/ed_state_vars.F90:{line}"
                        order = "flattened cohort index"
                        verification = "definition and units source checked; sample statistics only"
                    elif name.endswith("_PY") and name.startswith(("MMEAN_", "DMEAN_")):
                        metric = name.split("_", 1)[1][:-3]
                        if metric in KNOWN:
                            definition, units, line = KNOWN[metric]
                            source = f"ED/src/memory/ed_state_vars.F90:{line}"
                            order = "polygon index"
                            verification = "definition and units source checked; sample statistics only"
                    writer.writerow([kind, name, str(item.dtype), "x".join(map(str, item.shape)), order, units, minimum, maximum, missing, str(path.relative_to(ROOT)), definition, source, verification])
                handle.visititems(visit)

    diagnostic = REPORT / "ED2_cohort_diagnostics.csv"
    # One file per January 1 avoids treating 11,000 daily files as independent
    # vegetation observations while still showing demographic change by year.
    selected = [p for p in by_type.get("D", []) if "-01-01-" in p.name]
    with diagnostic.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["file", "year", "sites", "patches", "cohorts", "pfts", "dbh_min_cm", "dbh_max_cm", "stems_per_ha_sum", "basal_area_m2_ha_unweighted"])
        for path in selected:
            with h5py.File(path) as handle:
                dbh = np.asarray(handle["DBH"][()]).reshape(-1) if "DBH" in handle else np.array([])
                nplant = np.asarray(handle["NPLANT"][()]).reshape(-1) if "NPLANT" in handle else np.array([])
                pfts = np.asarray(handle["PFT"][()]).reshape(-1) if "PFT" in handle else np.array([])
                basal_area = float(np.sum(np.pi * (dbh / 200.0) ** 2 * nplant * 10000)) if len(dbh) == len(nplant) else ""
                writer.writerow([str(path.relative_to(ROOT)), path.name.split("-")[2], scalar(handle, "NSITES_GLOBAL"), scalar(handle, "NPATCHES_GLOBAL"), scalar(handle, "NCOHORTS_GLOBAL"), ";".join(map(str, sorted(set(pfts)))), float(dbh.min()) if len(dbh) else "", float(dbh.max()) if len(dbh) else "", float(nplant.sum() * 10000) if len(nplant) else "", basal_area])

    structure = REPORT / "ED2_output_structure.md"
    lines = ["# Existing HDF5 output structure", "", f"Source directory: `{OUTPUT.relative_to(ROOT)}`", "", "| Type | Files | First | Last |", "|---|---:|---|---|"]
    for kind, paths in sorted(by_type.items()):
        lines.append(f"| {kind} | {len(paths)} | {paths[0].name} | {paths[-1].name} |")
    lines += ["", "Dataset shapes and sampled values are in `ED2_variable_inventory.csv`. Each output file represents one timestamp and grid index in its filename. Array dimension order and scientific definitions require source-level verification. The inventory statistics describe the first file of each type, not the full temporal range.", "", "`PACO_ID`/`PACO_N` and `SIPA_ID`/`SIPA_N` encode hierarchy offsets and counts; do not aggregate cohort quantities without patch and site area weights."]
    structure.write_text("\n".join(lines) + "\n")
    print(f"Audited {len(files)} HDF5 files; wrote {inventory}, {diagnostic}, {structure}")


if __name__ == "__main__":
    main()
