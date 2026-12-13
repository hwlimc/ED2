#!/usr/bin/env python3
"""Export the verified FLA factorial starting inventory by patch and cohort."""
import csv
from pathlib import Path

import h5py
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
DESIGN = ROOT / "projects/fla/config/init/patch_design.csv"
HISTORY = ROOT / "projects/fla/scratch/outputs/fla-factorial-smoke/history-S-1991-01-01-000000-g01.h5"
REPORT = ROOT / "projects/fla/logs/reports/FLA_initial_patch_sizes.csv"
PFT_LABELS = {5: "C3 grass proxy", 6: "Scots pine proxy",
              8: "Norway spruce proxy", 9: "Birch proxy"}


def main():
    with DESIGN.open(newline="") as stream:
        design = list(csv.DictReader(stream))
    rows = []
    with h5py.File(HISTORY) as history:
        np.testing.assert_array_equal(history["SIPA_N"][:], [16])
        np.testing.assert_array_equal(history["PACO_N"][:], np.full(len(design), 5))
        np.testing.assert_allclose(history["AREA"][:], [float(row["fraction_of_site"]) for row in design])
        starts = history["PACO_ID"][:].astype(int) - 1
        dbh, height, density, pft = (history[key][:] for key in ("DBH", "HEIGHT", "NPLANT", "PFT"))
        for patch, start in zip(design, starts, strict=True):
            for i in range(start, start + 5):
                pft_id = int(pft[i])
                rows.append(dict(site=patch["site"], block=patch["block"], patch=patch["patch"],
                                 treatment=patch["treatment"], cohort_in_patch=i-start+1,
                                 pft=pft_id, label=PFT_LABELS[pft_id], dbh_cm=f"{dbh[i]:.5g}",
                                 height_m=f"{height[i]:.5g}", plants_per_ha=f"{density[i]*10000:.6g}"))
    with REPORT.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} cohort records to {REPORT}")


if __name__ == "__main__":
    main()
