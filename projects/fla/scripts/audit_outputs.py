#!/usr/bin/env python3
"""Inventory ED2 output structure and sample demographic state without altering data."""

import argparse
import csv
import re
from pathlib import Path

import h5py
import numpy as np


def scalar(handle, name):
    return int(np.asarray(handle[name][()]).reshape(-1)[0]) if name in handle else None


def write_inventory(sample, destination):
    with h5py.File(sample) as handle, destination.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["dataset", "dtype", "shape", "units_attribute", "definition_status", "sample_min", "sample_max", "sample_nonfinite_count", "sample_file"])
        for name in sorted(handle):
            item = handle[name]
            if not isinstance(item, h5py.Dataset):
                continue
            data = item[()]
            numeric = np.asarray(data)
            finite = numeric[np.isfinite(numeric)] if np.issubdtype(numeric.dtype, np.number) else np.array([])
            units = item.attrs.get("units", "")
            if isinstance(units, bytes):
                units = units.decode(errors="replace")
            writer.writerow([name, str(item.dtype), "x".join(map(str, item.shape)), units,
                             "requires Fortran verification", float(finite.min()) if finite.size else "",
                             float(finite.max()) if finite.size else "",
                             int(numeric.size - finite.size) if np.issubdtype(numeric.dtype, np.number) else "",
                             str(sample)])


def write_diagnostics(files, destination):
    with destination.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["file", "date", "sites", "patches", "cohorts", "distinct_pfts", "pft_ids", "dbh_min_cm", "dbh_max_cm", "npp_py_min", "npp_py_max", "gpp_py_min", "gpp_py_max"])
        for path in files:
            with h5py.File(path) as handle:
                pfts = np.asarray(handle["PFT"][()]) if "PFT" in handle else np.array([])
                dbh = np.asarray(handle["DBH"][()]) if "DBH" in handle else np.array([])
                npp = np.asarray(handle["DMEAN_NPP_PY"][()]) if "DMEAN_NPP_PY" in handle else np.array([])
                gpp = np.asarray(handle["DMEAN_GPP_PY"][()]) if "DMEAN_GPP_PY" in handle else np.array([])
                date = re.search(r"\d{4}-\d{2}-\d{2}", path.name)
                writer.writerow([str(path), date.group() if date else "", scalar(handle, "NSITES_GLOBAL"),
                                 scalar(handle, "NPATCHES_GLOBAL"), scalar(handle, "NCOHORTS_GLOBAL"),
                                 len(np.unique(pfts)), ";".join(map(str, np.unique(pfts))),
                                 float(dbh.min()) if dbh.size else "", float(dbh.max()) if dbh.size else "",
                                 float(npp.min()) if npp.size else "", float(npp.max()) if npp.size else "",
                                 float(gpp.min()) if gpp.size else "", float(gpp.max()) if gpp.size else ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path, help="directory containing ED2 HDF5 output")
    parser.add_argument("report_dir", type=Path, help="destination for CSV reports")
    args = parser.parse_args()
    files = sorted(args.output_dir.glob("analysis-D-*.h5"))
    if not files:
        parser.error("no daily analysis files found")
    # First day, last day, and January 1 each year capture both the initial state and change.
    selected = sorted({files[0], files[-1], *(p for p in files if "-01-01-" in p.name)})
    args.report_dir.mkdir(parents=True, exist_ok=True)
    write_inventory(files[0], args.report_dir / "ED2_variable_inventory.csv")
    write_diagnostics(selected, args.report_dir / "ED2_cohort_diagnostics.csv")
    print(f"Inventoried {len(files)} daily files; sampled {len(selected)} dates: {args.report_dir}")


if __name__ == "__main__":
    main()
