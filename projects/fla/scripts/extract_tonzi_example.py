#!/usr/bin/env python3
"""Copy the bundled EDTS Tonzi patch and cohort records into reviewable CSVs."""

import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "EDTS" / "tonzi"
OUTPUT = ROOT / "projects" / "fla" / "data" / "examples" / "tonzi"
STEM = "Tonzi_Simple3PFT_20191017.lat38.432lon-120.966"


def read_tsv(path: Path, expected: list[str]) -> list[dict[str, str]]:
    with path.open(newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        if reader.fieldnames != expected:
            raise ValueError(f"Unexpected columns in {path}: {reader.fieldnames}")
        rows = list(reader)
    if not rows or any(None in row for row in rows):
        raise ValueError(f"Missing or malformed records in {path}")
    return rows


def write_csv(path: Path, columns: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows({column: row[column] for column in columns} for row in rows)


def main() -> None:
    patch_columns = [
        "time", "patch", "trk", "age", "area", "water", "fsc", "stsc",
        "stsl", "ssc", "psc", "msn", "fsn",
    ]
    cohort_columns = [
        "time", "patch", "cohort", "dbh", "hite", "pft", "n", "bdead",
        "balive", "avgRg",
    ]
    patches = read_tsv(SOURCE / f"{STEM}.pss", patch_columns)
    cohorts = read_tsv(SOURCE / f"{STEM}.css", cohort_columns)
    patch_ids = {row["patch"] for row in patches}
    if len(patch_ids) != len(patches):
        raise ValueError("Patch IDs must be unique")
    if any(row["patch"] not in patch_ids for row in cohorts):
        raise ValueError("Cohort references a missing patch")
    if abs(sum(float(row["area"]) for row in patches) - 1.0) > 1e-8:
        raise ValueError("Patch area fractions do not sum to one")

    OUTPUT.mkdir(parents=True, exist_ok=True)
    write_csv(OUTPUT / "tonzi_patches.csv", patch_columns, patches)
    write_csv(OUTPUT / "tonzi_cohorts.csv", cohort_columns, cohorts)
    soil_columns = ["patch", "fsc", "stsc", "stsl", "ssc", "psc", "msn", "fsn"]
    write_csv(OUTPUT / "tonzi_soil_pools.csv", soil_columns, patches)
    print(f"Extracted {len(patches)} patches and {len(cohorts)} cohorts to {OUTPUT}")


if __name__ == "__main__":
    main()
