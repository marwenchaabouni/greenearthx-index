"""Location factors and localised escalation.

The index is on a US Gulf Coast basis. These tests pin the shipped location
table, the lookup, and the arithmetic of applying a factor, so the localised
path cannot drift from the documented behaviour.
"""

from __future__ import annotations

import csv
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from greenearthx_index import escalate_local, factor_for, locations  # noqa: E402
from greenearthx_index.constants import LOCATION_FACTOR_BASIS, LOCATION_FACTORS  # noqa: E402
from greenearthx_index.sources import read_pinned  # noqa: E402

DATA = ROOT / "data"
SHIPPED = DATA / "location_factors.csv"


class TestTable(unittest.TestCase):
    def test_table_is_not_empty(self):
        self.assertGreater(len(LOCATION_FACTORS), 10)

    def test_basis_location_has_factor_one(self):
        self.assertEqual(factor_for(LOCATION_FACTOR_BASIS), 1.0)

    def test_every_factor_is_positive(self):
        for row in LOCATION_FACTORS:
            with self.subTest(location=row["location"]):
                self.assertGreater(row["factor"], 0)

    def test_locations_are_unique(self):
        names = locations.names()
        self.assertEqual(len(names), len(set(names)))

    def test_every_row_has_a_region(self):
        for row in LOCATION_FACTORS:
            with self.subTest(location=row["location"]):
                self.assertTrue(row["region"])


class TestLookup(unittest.TestCase):
    def test_known_location(self):
        self.assertAlmostEqual(factor_for("Germany"), 1.11, places=6)

    def test_unknown_location_raises(self):
        with self.assertRaises(KeyError):
            factor_for("Atlantis")


class TestEscalation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read_pinned(DATA / "annual_series.csv")

    def test_basis_location_matches_the_plain_ratio(self):
        from greenearthx_index import build

        result = build(self.data, horizon=2030)
        index = {r["year"]: r["index"] for r in result.rows}
        expected = 100_000 * index[2030] / index[2022]
        got = escalate_local(100_000, 2022, 2030, LOCATION_FACTOR_BASIS, self.data)
        self.assertAlmostEqual(got, expected, places=6)

    def test_escalation_scales_with_the_factor(self):
        us = escalate_local(100_000, 2022, 2030, LOCATION_FACTOR_BASIS, self.data)
        de = escalate_local(100_000, 2022, 2030, "Germany", self.data)
        self.assertAlmostEqual(de / us, factor_for("Germany"), places=6)

    def test_the_index_ratio_is_location_independent(self):
        us = escalate_local(1.0, 2022, 2030, LOCATION_FACTOR_BASIS, self.data)
        au = escalate_local(1.0, 2022, 2035, "Australia", self.data)
        us35 = escalate_local(1.0, 2022, 2035, LOCATION_FACTOR_BASIS, self.data)
        self.assertAlmostEqual(au / us35, factor_for("Australia"), places=6)
        self.assertGreater(us35, us)

    def test_escalate_to_a_location_and_back(self):
        # The factor converts a US cost to a local cost, so returning to the US
        # basis divides by the same factor.
        there = escalate_local(123_456.0, 2018, 2031, "Japan", self.data)
        back = escalate_local(there, 2031, 2018, LOCATION_FACTOR_BASIS, self.data)
        self.assertAlmostEqual(back / factor_for("Japan"), 123_456.0, places=6)


class TestShippedFile(unittest.TestCase):
    def test_shipped_csv_matches_the_constants(self):
        with open(SHIPPED, newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), len(LOCATION_FACTORS))
        shipped = {r["location"]: float(r["factor"]) for r in rows}
        for row in LOCATION_FACTORS:
            with self.subTest(location=row["location"]):
                self.assertAlmostEqual(shipped[row["location"]], row["factor"], places=2)

    def test_shipped_csv_records_the_basis(self):
        with open(SHIPPED, newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertTrue(all(r["basis"] == LOCATION_FACTOR_BASIS for r in rows))


if __name__ == "__main__":
    unittest.main()
