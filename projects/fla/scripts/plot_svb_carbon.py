"""Extract and plot monthly polygon carbon fluxes for the Svartberget point run."""
import csv
from datetime import date
from pathlib import Path

import h5py
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

run = Path(__file__).resolve().parents[1] / "outputs" / "svb-1991-2020"
fields = ("GPP", "NPP", "NEP")
rows = []
for path in sorted(run.glob("analysis-E-*-g01.h5")):
    year, month = path.name.split("-")[2:4]
    with h5py.File(path) as h:
        rows.append([date(int(year), int(month), 1)] +
                    [h[f"MMEAN_{field}_PY"][()].item() for field in fields])
if not rows:
    raise SystemExit(f"No monthly analysis files in {run}")
out = run / "figures"
out.mkdir(exist_ok=True)
with (out / "monthly_carbon.csv").open("w", newline="") as stream:
    writer = csv.writer(stream)
    writer.writerow(["month"] + [f"{k}_kgC_m2_yr" for k in fields])
    writer.writerows(rows)
fig, axes = plt.subplots(3, 1, sharex=True, figsize=(11, 6), layout="constrained")
for i, (axis, field, color) in enumerate(zip(axes, fields, ("forestgreen", "teal", "sienna")), 1):
    axis.plot([row[0] for row in rows], [row[i] for row in rows], color=color, linewidth=1)
    axis.axhline(0, color="grey", linewidth=0.5)
    axis.set_ylabel(field)
fig.suptitle("Svartberget · monthly mean carbon fluxes")
fig.supylabel("kg C m⁻² yr⁻¹")
fig.savefig(out / "monthly_carbon.png", dpi=160)
print(f"{len(rows)} months, {rows[0][0]} to {rows[-1][0]}: {out}")
