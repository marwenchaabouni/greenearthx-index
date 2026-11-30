"""Tests for the index construction. Standard library only, no network."""

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from greenearthx_index.constants import (  # noqa: E402
    ANCHOR_VALUE,
    ANCHOR_YEAR,
    BETA,
    CALIBRATION,
    CEPCI_2002_CATEGORIES,
    CEPCI_PUBLISHED,
    CEPCI_REFERENCE,
    FACTORS,
    WEIGHTS,
)
from greenearthx_index.model import basket, build, cycle_term  # noqa: E402
from greenearthx_index.sources import read_pinned  # noqa: E402

DATA = ROOT / "data" / "annual_series.csv"


class TestWeights(unittest.TestCase):
    def test_weights_sum_to_one(self):
        # The published 2002 shares total 0.999 because the table rounds; the
        # weights used here are normalised by that total.
        self.assertAlmostEqual(sum(WEIGHTS.values()), 1.0, places=6)

    def test_raw_shares_are_the_published_ones(self):
        self.assertAlmostEqual(sum(CEPCI_2002_CATEGORIES.values()), 0.999, places=6)

    def test_every_weight_is_positive(self):
        for name, weight in WEIGHTS.items():
            with self.subTest(factor=name):
                self.assertGreater(weight, 0)

    def test_six_factors(self):
        self.assertEqual(len(FACTORS), 6)


class TestModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read_pinned(DATA)
        cls.result = build(cls.data)

    def test_beta_reproduces_the_paper(self):
        # The control re-fits beta on the frozen window; it must land next to
        # the published 0.0961 or the input series changed meaning.
        self.assertAlmostEqual(self.result.beta_check, BETA, delta=0.002)

    def test_backtest_deviation(self):
        # Published in-sample MAD is 1.4%; allow a small band for data revisions.
        self.assertLess(self.result.mad, 0.018)
        self.assertGreater(self.result.mad, 0.009)

    def test_worst_year_is_the_2021_supply_shock(self):
        self.assertEqual(self.result.max_dev_year, 2021)
        self.assertAlmostEqual(self.result.max_dev, 0.053, delta=0.01)

    def test_join_is_exact_at_the_anchor(self):
        self.assertAlmostEqual(self.result.row(ANCHOR_YEAR)["index"], ANCHOR_VALUE, places=6)

    def test_history_is_untouched(self):
        for year, value in CEPCI_PUBLISHED.items():
            with self.subTest(year=year):
                self.assertAlmostEqual(self.result.row(year)["index"], value, places=6)

    def test_cycle_term_is_zero_at_the_base_year(self):
        from greenearthx_index.constants import BASE_YEAR

        self.assertEqual(cycle_term(self.data, BASE_YEAR), 0.0)

    def test_basket_is_one_at_the_base_year(self):
        from greenearthx_index.constants import BASE_YEAR

        self.assertAlmostEqual(basket(self.data)[BASE_YEAR], 1.0, places=9)

    def test_2025_tracks_the_derived_reference(self):
        reference = CEPCI_REFERENCE[2025]["value"]
        measured = self.result.row(2025)["index"]
        self.assertLess(abs(measured / reference - 1), 0.03)

    def test_no_derived_value_is_labelled_published(self):
        # cepci_published carries a value only where CEPCI published one, which
        # is 2024 and earlier. The 2025 level is derived and lives in its own
        # column, so no derived number is ever presented as published.
        for row in self.result.rows:
            if row["cepci_published"]:
                with self.subTest(year=row["year"]):
                    self.assertIn(row["year"], CEPCI_PUBLISHED)
        self.assertEqual(self.result.row(2025)["cepci_published"], "")
        self.assertEqual(self.result.row(2025)["cepci_reference"], "812.8")
        self.assertEqual(self.result.row(2026)["cepci_reference"], "")

    def test_partial_year_is_not_treated_as_complete(self):
        self.assertEqual(self.result.latest, 2026)
        self.assertEqual(self.result.last_complete, 2025)

    def test_projected_band_is_ordered(self):
        for row in self.result.rows:
            if row["status"] == "projected":
                with self.subTest(year=row["year"]):
                    self.assertLessEqual(row["low"], row["index"])
                    self.assertLessEqual(row["index"], row["high"])

    def test_series_has_no_gaps(self):
        years = [row["year"] for row in self.result.rows]
        self.assertEqual(years, list(range(min(years), max(years) + 1)))

    def test_calibration_window_is_covered(self):
        for year in CALIBRATION:
            with self.subTest(year=year):
                self.assertIn(year, self.data.values["brent"])


class TestDeterminism(unittest.TestCase):
    def test_two_builds_are_identical(self):
        data = read_pinned(DATA)
        first = build(data).values()
        second = build(data).values()
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
