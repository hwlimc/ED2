"""Verify the dimensions, completeness and basic physical bounds of the FLA driver."""
import calendar
from pathlib import Path
import h5py
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
MET = ROOT / 'projects/fla/scratch/met'
KEYS = 'hgt tmp pres sh ugrd vgrd prate dlwrf nbdsf nddsf vbdsf vddsf'.split()


def main():
    hours = 0
    expected = set()
    for year in range(1991, 2021):
        for month in range(1, 13):
            count = 24 * calendar.monthrange(year, month)[1]
            path = MET / f'ED_MET_{year}{calendar.month_abbr[month].upper()}.h5'
            expected.add(path)
            with h5py.File(path) as f:
                for key in KEYS:
                    data = f[key][()]
                    if data.shape != (1, 1, count) or not np.isfinite(data).all():
                        raise ValueError(f'{path}: {key} has invalid geometry or missing values')
                    if key in ('tmp','pres') and data.min() <= 0:
                        raise ValueError(f'{path}: nonpositive {key}')
                    if key not in ('ugrd','vgrd') and data.min() < 0:
                        raise ValueError(f'{path}: negative {key}')
                    if key == 'sh' and data.max() >= 1:
                        raise ValueError(f'{path}: specific humidity exceeds physical range')
                    if key == 'hgt':
                        np.testing.assert_allclose(data, 150, err_msg=str(path))
                for key, value in [('lat',64.09),('lon',19.7)]:
                    np.testing.assert_allclose(f[key][:], [[value]], atol=1e-4)
            hours += count
    if set(MET.glob('ED_MET_*.h5')) != expected:
        raise ValueError('Unexpected monthly forcing file')
    print(f'{len(expected)} monthly files, {hours} hourly slots, 12 finite driver fields per slot')


if __name__ == '__main__':
    main()
