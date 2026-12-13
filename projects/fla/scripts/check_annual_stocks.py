"""Audit 1991 plantation recruitment and compare restart stocks with resolved fluxes."""
import calendar
import csv
from pathlib import Path

import h5py
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUTPUT = ROOT / 'scratch/fla/outputs/catchment-100ha-1991'
REPORT = ROOT / 'docs/catchment'


def stocks(year):
    with h5py.File(OUTPUT / f'history-S-{year}-01-01-000000-g01.h5') as f:
        np.testing.assert_array_equal(f['SIPA_N'][:], [1]*4)
        np.testing.assert_array_equal(f['DIST_TYPE'][:], [2]*4)
        weights = f['AREA_SI'][:].astype(float) * f['AREA'][:]
        np.testing.assert_allclose(weights.sum(), 1, atol=1e-6)
        return [np.average(f[key][:], weights=weights) for key in
                ('CBUDGET_INITIALSTORAGE', 'WBUDGET_INITIALSTORAGE')]


def main():
    rows = []
    flux = np.zeros(2)
    for month in range(1, 13):
        days = calendar.monthrange(1991, month)[1]
        with h5py.File(OUTPUT / f'analysis-D-1991-{month:02}-{days}-000000-g01.h5') as f:
            counts = []
            for first, count in zip(f['PACO_ID'][:], f['PACO_N'][:]):
                group = slice(first-1, first-1+count)
                counts.append(int(np.count_nonzero((f['PFT'][group] == 8) &
                            np.isclose(f['DBH'][group], 0.19830155, atol=1e-5))))
            rows.append([month, int(f['NCOHORTS_GLOBAL'][0]), *counts])
        with h5py.File(OUTPUT / f'analysis-Q-1991-{month:02}-00-000000-g01.h5') as f:
            def rate(name):
                return float(f[f'MMEAN_{name}_PY'][0])
            flux[0] += rate('NEP') * days / 365
            flux[1] += (rate('PCPG') + rate('VAPOR_AC') - rate('RUNOFF') -
                        rate('DRAINAGE')) * days * 86400
    with (REPORT / '1991_month_end_recruit_sizes.csv').open('w', newline='') as s:
        writer = csv.writer(s)
        writer.writerow(['month','cohorts',*[f'patch{i}_pft8_at_min_dbh' for i in range(1,5)]])
        writer.writerows(rows)
    with (REPORT / '1991_stock_flux_check.csv').open('w', newline='') as s:
        writer = csv.writer(s)
        writer.writerow(['quantity','unit','start','end','change','resolved_net_flux','unexplained_change'])
        for label, unit, a, b, net in zip(['carbon','water'],['kg C/m2','mm'],stocks(1991),stocks(1992),flux):
            writer.writerow([label,unit,a,b,b-a,net,b-a-net])


if __name__ == '__main__':
    main()
