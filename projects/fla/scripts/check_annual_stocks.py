"""Audit 1991 plantation recruitment and compare restart stocks with resolved fluxes."""
import calendar
import csv
from pathlib import Path
import xml.etree.ElementTree as ET

import h5py
import numpy as np

from analyze_catchment_year import ED2_YEAR_DAYS

ROOT = Path(__file__).resolve().parents[3]
OUTPUT = ROOT / 'projects/fla/scratch/outputs/catchment-100ha-1991'
REPORT = ROOT / 'docs/catchment'
KG_C_PER_UMOL = 1.20107e-8  # ED/src/memory/consts_coms.F90


def plantation_seed_input(months):
    """Reconstruct external seed rain for this IALLOM=2, PFT 8 experiment."""
    pfts = ET.parse(OUTPUT / 'history.xml').iter('pft')
    pft = next(pft for pft in pfts if int(pft.findtext('num')) == 8)
    seed_density = float(pft.findtext('seed_rain'))
    min_recruit_size = float(pft.findtext('min_recruit_size'))
    # IALLOM=2 defines min_recruit_size as one_plant_c times
    # 0.1 * minval(init_density). All PFTs start at 0.1 under this configuration.
    one_plant_c = min_recruit_size / 0.01
    return months * seed_density * one_plant_c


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
    atmospheric_carbon = 0.0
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
            flux[0] += rate('NEP') * days / ED2_YEAR_DAYS
            atmospheric_carbon += rate('CARBON_AC') * days * 86400 * KG_C_PER_UMOL
            flux[1] += (rate('PCPG') + rate('VAPOR_AC') - rate('RUNOFF') -
                        rate('DRAINAGE')) * days * 86400
    with (REPORT / '1991_month_end_recruit_sizes.csv').open('w', newline='') as s:
        writer = csv.writer(s)
        writer.writerow(['month','cohorts',*[f'patch{i}_pft8_at_min_dbh' for i in range(1,5)]])
        writer.writerows(rows)
    with (REPORT / '1991_stock_flux_check.csv').open('w', newline='') as s:
        writer = csv.writer(s)
        writer.writerow(['quantity','unit','start','end','change','resolved_net_flux','unexplained_change'])
        start, end = stocks(1991), stocks(1992)
        if any(min(row[2:]) < 1 for row in rows):
            raise ValueError('Expected evidence of monthly PFT 8 recruitment in all plantation patches')
        carbon_fluxes = {
            'carbon_nep': flux[0],
            'carbon_atmospheric_exchange': atmospheric_carbon,
            'carbon_exchange_plus_seed_rain': atmospheric_carbon + plantation_seed_input(len(rows)),
        }
        for label, net in carbon_fluxes.items():
            writer.writerow([label, 'kg C/m2', start[0], end[0], end[0]-start[0], net, end[0]-start[0]-net])
        writer.writerow(['water', 'mm', start[1], end[1], end[1]-start[1], flux[1], end[1]-start[1]-flux[1]])


if __name__ == '__main__':
    main()
