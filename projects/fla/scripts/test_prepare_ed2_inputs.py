import unittest
from datetime import date

import numpy as np

from prepare_ed2_inputs import convert, forcing_window


class ForcingConversionTest(unittest.TestCase):
    def test_lookahead_crosses_year_boundary(self):
        self.assertEqual(forcing_window(date(2011, 12, 1)), (date(2012, 2, 1), date(2012, 3, 1)))

    def test_accumulation_formats_agree_across_midnight(self):
        increments = np.linspace(0.00001, 0.00024, 24)
        accumulated = np.r_[0.003, np.cumsum(increments)[:-1]]
        state = {"t2m": 280, "d2m": 275, "sp": 100000, "u10": 3, "v10": -4,
                 "ssrd": 0}
        current = {name: np.full(24, value, dtype=float) for name, value in state.items()}
        following = {name: np.array([value], dtype=float) for name, value in state.items()}
        standard = {**current, "tp": accumulated, "strd": np.r_[72000, np.arange(1, 24) * 30000]}
        standard_next = {**following, "tp": np.array([increments.sum()]), "strd": np.array([720000])}
        arco = {**current, "tp": np.r_[0.00025, increments[:-1]], "strd": np.full(24, 30000)}
        arco_next = {**following, "tp": increments[-1:], "strd": np.array([30000])}

        args = (date(2011, 1, 1), (64.09, 19.42), 40)
        standard_values, _ = convert(standard, standard_next, "standard", *args)
        arco_values, _ = convert(arco, arco_next, "arco", *args)
        for field in standard_values:
            np.testing.assert_allclose(standard_values[field], arco_values[field])
        np.testing.assert_allclose(arco_values["prate"], increments * 1000 / 3600)
        np.testing.assert_array_equal(arco_values["vgrd"], np.full(24, -4))


if __name__ == "__main__":
    unittest.main()
