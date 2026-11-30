"""The behaviour of the index, written as an executable specification.

These tests state what the index guarantees to anyone who uses it, in the
language a reviewer would use, so the behaviour is auditable without reading
the model. They are deliberately about the contract, not the internal steps:

  * it fills the gap that motivates it (a defined value past the last open CEPCI year);
  * its history is untouched (any two published years reproduce CEPCI exactly);
  * its join is exact (2024 equals the published value);
  * its forward path is one rate compounded after a single transition;
  * its band always contains the central path and never narrows with the horizon;
  * its two exported files agree, and reading them twice gives the same answer.
"""

from __future__ import annotations

import csv
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from greenearthx_index import validation as v  # noqa: E402
from greenearthx_index.constants import (  # noqa: E402
    ANCHOR_VALUE,
    ANCHOR_YEAR,
    CEPCI_PUBLISHED,
    HORIZON,
)
from greenearthx_index.model import build  # noqa: E402
from greenearthx_index.sources import read_pinned  # noqa: E402

NARROW = ROOT / "data" / "cepci_extended.csv"
WIDE = ROOT / "data" / "greenearthx_index.csv"


def table(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


class TestGapIsFilled(unittest.TestCase):
    """The reason the index exists: a target year past the open CEPCI table."""

    @classmethod
    def setUpClass(cls):
        cls.narrow = {int(r["year"]): float(r["cepci"]) for r in table(NARROW)}

    def test_the_open_cepci_table_stops_before_the_horizon(self):
        self.assertEqual(max(CEPCI_PUBLISHED), ANCHOR_YEAR)
        self.assertGreater(HORIZON, ANCHOR_YEAR)

    def test_a_target_year_after_the_last_open_year_is_defined(self):
        for year in (2027, 2030, 2035):
            with self.subTest(year=year):
                self.assertIn(year, self.narrow)

    def test_every_year_between_is_present_with_no_gap(self):
        years = sorted(self.narrow)
        self.assertEqual(years, list(range(min(years), max(years) + 1)))


class TestHistoryIsUntouched(unittest.TestCase):
    """Any historical escalation returns exactly what CEPCI would return."""

    @classmethod
    def setUpClass(cls):
        rows = {int(r["year"]): float(r["index"]) for r in table(WIDE)}
        cls.index = rows
        cls.narrow = {int(r["year"]): float(r["cepci"]) for r in table(NARROW)}

    def test_the_join_is_exact(self):
        self.assertAlmostEqual(self.index[ANCHOR_YEAR], ANCHOR_VALUE, places=6)

    def test_published_years_equal_published_values(self):
        for year, value in CEPCI_PUBLISHED.items():
            with self.subTest(year=year):
                self.assertAlmostEqual(self.index[year], value, places=6)

    def test_a_historical_ratio_matches_cepci(self):
        expected = CEPCI_PUBLISHED[2020] / CEPCI_PUBLISHED[2015]
        self.assertAlmostEqual(self.narrow[2020] / self.narrow[2015], expected, places=2)


class TestForwardIsOneScenario(unittest.TestCase):
    """The forward path is one rate compounded, not independent yearly guesses."""

    @classmethod
    def setUpClass(cls):
        cls.data = read_pinned(ROOT / "data" / "annual_series.csv")
        cls.rows = v.forward_decomposition(cls.data)

    def test_growth_is_constant_after_the_transition(self):
        rates = [r["growth"] for r in self.rows[1:]]
        self.assertLess(max(rates) - min(rates), 1e-9)

    def test_the_transition_year_carries_a_cycle_step(self):
        first = self.rows[0]
        self.assertGreater(first["cycle_step"], 0)
        self.assertGreater(first["growth"], first["basket_growth"])

    def test_the_central_path_rises_every_year(self):
        values = [r["value"] for r in self.rows]
        self.assertEqual(values, sorted(values))
        self.assertEqual(len(values), len(set(values)))


class TestBandContract(unittest.TestCase):
    """The band always contains the central path and never narrows."""

    @classmethod
    def setUpClass(cls):
        cls.data = read_pinned(ROOT / "data" / "annual_series.csv")
        cls.envelope = v.error_envelope(cls.data)
        cls.result = build(cls.data, band=cls.envelope)

    def test_band_contains_the_central_path(self):
        for row in self.result.rows:
            if row["status"] == "projected":
                with self.subTest(year=row["year"]):
                    self.assertLessEqual(row["low"], row["index"])
                    self.assertLessEqual(row["index"], row["high"])

    def test_half_width_never_narrows_with_the_horizon(self):
        widths = [self.envelope[h] for h in sorted(self.envelope)]
        self.assertEqual(widths, sorted(widths))

    def test_the_band_has_a_floor(self):
        for horizon, width in self.envelope.items():
            with self.subTest(horizon=horizon):
                self.assertGreaterEqual(width, 0.05)


class TestExportsAgree(unittest.TestCase):
    """The two shipped files are the same series, and reading them is stable."""

    def test_narrow_and_wide_files_agree(self):
        wide = {int(r["year"]): float(r["index"]) for r in table(WIDE)}
        for row in table(NARROW):
            year = int(row["year"])
            with self.subTest(year=year):
                self.assertAlmostEqual(float(row["cepci"]), wide[year], places=1)

    def test_reading_the_file_twice_gives_the_same_table(self):
        self.assertEqual(table(NARROW), table(NARROW))


if __name__ == "__main__":
    unittest.main()
