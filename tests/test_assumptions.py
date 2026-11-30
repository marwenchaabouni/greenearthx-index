"""The assumption log and the code must agree.

`ASSUMPTIONS.md` is the human record of every choice in the index. Its
machine-readable block is compared here against the frozen constants, so the
log cannot drift from the implementation and the implementation cannot drift
from the log. If either side changes without the other, this file fails.

The test also checks the prose: every assumption row carries a unique id, so a
reader can cite a decision as A-17 rather than paraphrasing it.
"""

from __future__ import annotations

import inspect
import json
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from greenearthx_index import validation as v  # noqa: E402
from greenearthx_index.constants import (  # noqa: E402
    ANCHOR_VALUE,
    ANCHOR_YEAR,
    BASE_YEAR,
    BETA,
    CALIBRATION,
    CYCLE_LAG,
    FACTORS,
    HORIZON,
    LOCATION_FACTOR_BASIS,
    TREND_WINDOW,
)

LOG = ROOT / "ASSUMPTIONS.md"

BLOCK = re.compile(r"```json assumptions\s*\n(.*?)\n```", re.DOTALL)
ROW = re.compile(r"^\|\s*(A-\d{2})\s*\|", re.MULTILINE)


class TestAssumptionBlock(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = LOG.read_text(encoding="utf-8")
        match = BLOCK.search(cls.text)
        if match is None:
            raise AssertionError("ASSUMPTIONS.md has no 'json assumptions' block")
        cls.core = json.loads(match.group(1))

    def test_block_is_valid_json(self):
        self.assertIsInstance(self.core, dict)

    def test_base_year_matches_the_code(self):
        self.assertEqual(self.core["base_year"], BASE_YEAR)

    def test_anchor_matches_the_code(self):
        self.assertEqual(self.core["anchor_year"], ANCHOR_YEAR)
        self.assertAlmostEqual(self.core["anchor_value"], ANCHOR_VALUE, places=6)

    def test_beta_matches_the_code(self):
        self.assertAlmostEqual(self.core["beta"], BETA, places=6)

    def test_lag_matches_the_code(self):
        self.assertEqual(self.core["cycle_lag_years"], CYCLE_LAG)

    def test_trend_window_matches_the_code(self):
        self.assertEqual(self.core["trend_window_years"], TREND_WINDOW)

    def test_horizon_matches_the_code(self):
        self.assertEqual(self.core["horizon_year"], HORIZON)

    def test_calibration_window_matches_the_code(self):
        self.assertEqual(self.core["calibration_first_year"], CALIBRATION[0])
        self.assertEqual(self.core["calibration_last_year"], CALIBRATION[-1])

    def test_factor_count_matches_the_code(self):
        self.assertEqual(self.core["factor_count"], len(FACTORS))

    def test_location_basis_matches_the_code(self):
        self.assertEqual(self.core["location_basis_region"], LOCATION_FACTOR_BASIS)

    def test_band_floor_matches_the_envelope_default(self):
        default = inspect.signature(v.error_envelope).parameters["floor"].default
        self.assertAlmostEqual(self.core["band_floor_fraction"], default, places=6)


class TestAssumptionRows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = LOG.read_text(encoding="utf-8")
        cls.ids = ROW.findall(cls.text)

    def test_there_are_assumption_rows(self):
        self.assertGreater(len(self.ids), 20)

    def test_ids_are_unique(self):
        self.assertEqual(len(self.ids), len(set(self.ids)))

    def test_ids_are_sequential(self):
        expected = [f"A-{n:02d}" for n in range(1, len(self.ids) + 1)]
        self.assertEqual(self.ids, expected)

    def test_every_row_has_a_choice_and_a_rationale(self):
        # Each row is | id | assumption | choice | rationale |, so five pipes.
        for line in self.text.splitlines():
            stripped = line.strip()
            if stripped.startswith("| A-"):
                with self.subTest(row=stripped[:48]):
                    self.assertEqual(stripped.count("|"), 5)


if __name__ == "__main__":
    unittest.main()
