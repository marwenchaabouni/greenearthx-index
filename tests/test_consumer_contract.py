"""The contract a downstream cost model depends on.

The two-column file is read by anything that escalates a cost with a ratio.
These tests pin the format and the arithmetic, and they do it without importing
any external package, so the guarantee holds in a bare environment.
"""

import csv
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

NARROW = ROOT / "data" / "cepci_extended.csv"
WIDE = ROOT / "data" / "greenearthx_index.csv"


def read_rows(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


class TestFormat(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read_rows(NARROW)

    def test_header(self):
        with open(NARROW, newline="", encoding="utf-8") as handle:
            self.assertEqual(next(csv.reader(handle)), ["year", "cepci"])

    def test_two_columns_only(self):
        self.assertTrue(all(set(row) == {"year", "cepci"} for row in self.rows))

    def test_years_are_contiguous_integers(self):
        years = [int(row["year"]) for row in self.rows]
        self.assertEqual(years, list(range(min(years), max(years) + 1)))

    def test_range_covers_1990_to_2035(self):
        years = {int(row["year"]) for row in self.rows}
        self.assertEqual((min(years), max(years)), (1990, 2035))

    def test_values_are_positive_floats(self):
        for row in self.rows:
            with self.subTest(year=row["year"]):
                self.assertGreater(float(row["cepci"]), 0)

    def test_narrow_file_matches_the_wide_series(self):
        wide = {int(row["year"]): float(row["index"]) for row in read_rows(WIDE)}
        for row in self.rows:
            year = int(row["year"])
            with self.subTest(year=year):
                self.assertAlmostEqual(float(row["cepci"]), wide[year], places=1)


class TestEscalation(unittest.TestCase):
    def setUp(self):
        self.table = {int(row["year"]): float(row["cepci"]) for row in read_rows(NARROW)}

    def escalate(self, cost, source, target):
        return cost * self.table[target] / self.table[source]

    def test_a_future_year_is_defined(self):
        self.assertIn(2030, self.table)
        self.assertGreater(self.escalate(100_000, 2022, 2030), 100_000)

    def test_ratio_is_symmetric(self):
        up = self.escalate(100_000, 2015, 2030)
        down = self.escalate(up, 2030, 2015)
        self.assertAlmostEqual(down, 100_000, places=6)

    def test_identical_years_do_not_move_the_cost(self):
        self.assertAlmostEqual(self.escalate(123_456.0, 2026, 2026), 123_456.0, places=6)

    def test_published_history_is_untouched(self):
        # 2015 to 2020 must reproduce the published ratio exactly.
        expected = 596.2 / 556.8
        self.assertAlmostEqual(self.escalate(1.0, 2015, 2020), expected, places=2)


if __name__ == "__main__":
    unittest.main()
