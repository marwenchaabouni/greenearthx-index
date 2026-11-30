"""Regression guard: rebuilding from the pinned data must reproduce the shipped CSVs.

If this test fails, either the pinned data moved or the model changed without the
published files being regenerated. Run `python -m greenearthx_index build` and
commit the result, or explain the change in the changelog.
"""

import csv
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from greenearthx_index.model import build  # noqa: E402
from greenearthx_index.sources import read_pinned  # noqa: E402
from greenearthx_index.validation import error_envelope  # noqa: E402

DATA = ROOT / "data"


def load(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


class TestShippedFiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = read_pinned(DATA / "annual_series.csv")
        cls.result = build(data, band=error_envelope(data))
        cls.series = load(DATA / "greenearthx_index.csv")
        cls.narrow = load(DATA / "cepci_extended.csv")

    def test_series_row_count_matches(self):
        self.assertEqual(len(self.series), len(self.result.rows))

    def test_series_values_reproduce(self):
        for expected, row in zip(self.result.rows, self.series):
            with self.subTest(year=row["year"]):
                self.assertEqual(int(row["year"]), expected["year"])
                self.assertAlmostEqual(float(row["index"]), expected["index"], places=1)
                self.assertAlmostEqual(float(row["low"]), expected["low"], places=1)
                self.assertAlmostEqual(float(row["high"]), expected["high"], places=1)
                self.assertEqual(row["status"], expected["status"])

    def test_narrow_file_matches_the_series(self):
        self.assertEqual(len(self.narrow), len(self.series))
        for wide, narrow in zip(self.series, self.narrow):
            with self.subTest(year=narrow["year"]):
                self.assertEqual(wide["year"], narrow["year"])
                self.assertAlmostEqual(float(wide["index"]), float(narrow["cepci"]), places=1)


if __name__ == "__main__":
    unittest.main()
