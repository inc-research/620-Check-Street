# SPDX-License-Identifier: MIT
import math
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import insurance as ins  # noqa: E402

M = dict(r=0.04, q=0.013, atm_ratio=0.9, skew=0.026)


class Claims(unittest.TestCase):
    def test_band(self):
        got = ins.claim([0.10, -0.03, -0.12, -0.50], 0.05, 0.20)
        np.testing.assert_allclose(got, [0, 0, 0.07, 0.15])

    def test_outcome_is_floor_and_cap(self):
        np.testing.assert_allclose(ins.outcome([-0.4, 0.05, 0.3], 0, 1, 0.08), [0, 0.05, 0.08])


class Pricing(unittest.TestCase):
    def test_textbook_value(self):
        # Hull, Options, Futures and Other Derivatives: S=42, K=40, r=10%, vol=20%, six months.
        self.assertAlmostEqual(float(ins.call(40, 0.5, 0.2, 0.1, 0, 42)), 4.76, 2)
        self.assertAlmostEqual(float(ins.put(40, 0.5, 0.2, 0.1, 0, 42)), 0.81, 2)

    def test_against_simulation(self):
        rng = np.random.default_rng(1)
        z = rng.standard_normal(2_000_000)
        ret = np.exp((0.04 - 0.013 - 0.02) + 0.2 * z) - 1
        sim = ins.claim(ret, 0.05, 0.20).mean() * math.exp(-0.04)
        flat = ins.premium(0.2, 0.05, 0.20, 1.0, 0.04, 0.013, 1.0, 0.0)
        self.assertAlmostEqual(sim, float(flat), 3)

    def test_bands_add_up(self):
        whole = ins.premium(0.2, 0, 0.3, 1, **M)
        parts = ins.premium(0.2, 0, 0.1, 1, **M) + ins.premium(0.2, 0.1, 0.3, 1, **M)
        self.assertAlmostEqual(float(whole), float(parts), 12)

    def test_fair_cap_makes_the_fund_cost_a_dollar(self):
        cap = ins.fair_cap(0.2, 0, 0.1, 1, **M)
        # Paying $1 for something worth $1: value at the start equals one.
        self.assertAlmostEqual(ins.fund_value(1, 1, 0, 0.1, cap, 0.2, **M), 1.0, 9)

    def test_deeper_buffer_lower_cap(self):
        caps = [ins.fair_cap(0.2, 0, b, 1, **M) for b in (0.1, 0.15, 0.3, 1.0)]
        self.assertEqual(caps, sorted(caps, reverse=True))

    def test_value_at_term_is_the_outcome(self):
        self.assertAlmostEqual(ins.fund_value(0.88, 0, 0, 0.1, 0.12, 0.2, **M), 0.98)

    def test_term_level(self):
        self.assertAlmostEqual(float(ins.term_level(0.4, 30 / 365, 0.04, 3)), 0.4)
        self.assertLess(float(ins.term_level(0.4, 1, 0.04, 3)), 0.4)
        self.assertAlmostEqual(float(ins.term_level(0.2, 1, 0.04, 3)), 0.2)


class Sampling(unittest.TestCase):
    def test_bootstrap_centres(self):
        x = np.random.default_rng(0).normal(3, 1, 400)
        b = ins.stationary_bootstrap_mean(x, 12, 2000, 7)
        self.assertAlmostEqual(b.mean(), x.mean(), 1)

    def test_windows(self):
        d = pd.bdate_range("2020-01-01", "2021-03-12")
        w = ins.windows(d, np.linspace(100, 200, len(d)), 12)
        # March 2021 is unfinished, so the last term ends in February.
        self.assertEqual(str(w.end.iloc[-1].date()), "2021-02-26")
        self.assertEqual(len(w), 2)
        self.assertTrue((w.low == 0).all())


if __name__ == "__main__":
    unittest.main()
