"""Integrate per-step ED2 budget diagnostics for the four-site 1991 run."""
import csv
from pathlib import Path

import h5py
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / "projects/fla/scratch/outputs/catchment-100ha-budget-1991"
REPORT = ROOT / "docs/catchment/1991_detailed_budget.csv"
CARBON = ("seed", "atm_loss", "yield_loss", "density", "depth")
WATER = ("precip", "atm_loss", "drainage", "runoff", "density", "capacity", "depth", "phenology")


def main():
    trace = np.genfromtxt(RUN / "analysis_budget_state_sites.txt", names=True)
    for name in trace.dtype.names:
        if not np.all(np.isfinite(trace[name])):
            raise ValueError(f"Nonfinite budget column {name}")
    with h5py.File(RUN / "history-S-1991-01-01-000000-g01.h5") as initial, \
         h5py.File(RUN / "history-S-1992-01-01-000000-g01.h5") as final:
        weights = initial["AREA_SI"][:].astype(float)
        for f in (initial, final):
            np.testing.assert_array_equal(f["SIPA_N"][:], [1] * 4)
            np.testing.assert_allclose(f["AREA_SI"][:], weights)
        weights /= weights.sum()
        snapshots = {}
        for quantity, key in [("carbon", "CBUDGET"), ("water", "WBUDGET")]:
            snapshots[quantity] = float(weights @ (final[key+"_INITIALSTORAGE"][:].astype(float) -
                                                   initial[key+"_INITIALSTORAGE"][:]))
    expected = np.arange(np.datetime64("1991-01-01T00:00:00"), np.datetime64("1992-01-01T00:00:00"),
                         np.timedelta64(600, "s"))
    if len(trace) != 4 * len(expected) or np.any(trace["patch"] != 1):
        raise ValueError("Unexpected patch count or time coverage")
    for site in range(1, 5):
        group = trace[trace["site"] == site]
        dates = np.array([f"{y:04.0f}-{m:02.0f}-{d:02.0f}" for y, m, d in
                          zip(group["year"], group["month"], group["day"])], dtype="datetime64[s]")
        times = dates + group["time"].astype("timedelta64[s]")
        np.testing.assert_array_equal(np.sort(times), expected)
        np.testing.assert_array_equal(group["dt_seconds"], np.full(len(expected), 600))
    row_weights = weights[trace["site"].astype(int)-1]
    result = []
    for quantity, terms, unit in [("carbon", CARBON, "kg C/m2"), ("water", WATER, "mm")]:
        def total(term):
            return float(np.sum(row_weights * trace[quantity+"_"+term]))
        contributions = {term: total(term) * (-1 if term in {"atm_loss","yield_loss","drainage","runoff"} else 1)
                         for term in terms}
        resolved = sum(contributions.values())
        delta = total("delta")
        residual = total("residual")
        np.testing.assert_allclose(delta-resolved, residual, atol=1e-5, rtol=0)
        values = {**contributions, "net_flux": resolved, "step_storage_change": delta,
                  "step_residual": residual, "restart_storage_change": snapshots[quantity],
                  "restart_minus_net_flux": snapshots[quantity]-resolved,
                  "restart_minus_step_storage": snapshots[quantity]-delta}
        result.extend((quantity, term, unit, value) for term, value in values.items())
    with REPORT.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("quantity", "term", "unit", "weighted_total"))
        writer.writerows(result)
    print(f"Verified {len(trace)} site budget records and wrote {REPORT}")


if __name__ == "__main__":
    main()
