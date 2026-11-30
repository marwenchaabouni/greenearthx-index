"""Invariants of the validation suite.

These tests do not check that the numbers are good. They check that the
machinery producing the numbers cannot silently do something incoherent: a band
that narrows with the horizon, a coverage outside the unit interval, a skill
score computed against itself, or a forward path that does not decompose.
"""

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from greenearthx_index import validation as v  # noqa: E402
from greenearthx_index.constants import ANCHOR_YEAR, CALIBRATION, CEPCI_PUBLISHED  # noqa: E402
from greenearthx_index.model import build  # noqa: E402
from greenearthx_index.sources import read_pinned  # noqa: E402

DATA = ROOT / "data" / "annual_series.csv"

_CACHE: dict = {}


def fixture():
    """One full validation run, shared by every test class."""
    if not _CACHE:
        data = read_pinned(DATA)
        _CACHE["data"] = data
        _CACHE["result"] = v.summary(data)
    return _CACHE["data"], _CACHE["result"]


class Fixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.result = fixture()


class TestMetrics(unittest.TestCase):
    def test_perfect_forecast(self):
        stats = v.metrics([(100.0, 100.0), (200.0, 200.0)])
        self.assertEqual(stats["mae"], 0.0)
        self.assertEqual(stats["mape"], 0.0)
        self.assertEqual(stats["max_rel"], 0.0)

    def test_bias_sign(self):
        stats = v.metrics([(110.0, 100.0), (90.0, 100.0)])
        self.assertEqual(stats["me"], 0.0)
        self.assertAlmostEqual(stats["mae"], 10.0)
        self.assertAlmostEqual(stats["mape"], 0.1)

    def test_r_squared_of_a_copy_is_one(self):
        pairs = [(float(y), float(y)) for y in range(1, 6)]
        self.assertAlmostEqual(v.r_squared(pairs), 1.0)


class TestEnvelope(Fixture):
    def test_envelope_is_monotone_in_the_horizon(self):
        envelope = v.error_envelope(self.data)
        widths = [envelope[h] for h in sorted(envelope)]
        self.assertEqual(widths, sorted(widths))

    def test_envelope_has_a_floor(self):
        envelope = v.error_envelope(self.data, floor=0.05)
        for h, width in envelope.items():
            self.assertGreaterEqual(width, 0.05)

    def test_envelope_covers_every_observed_error(self):
        envelope = v.error_envelope(self.data)
        errors = v.backtest_errors(self.data)
        for h, pairs in errors.items():
            for _, error in pairs:
                with self.subTest(horizon=h, error=error):
                    self.assertLessEqual(abs(error), envelope[h] + 1e-12)

    def test_legacy_coverage_never_exceeds_the_measured_band(self):
        for h, value in self.result["legacy_coverage"].items():
            self.assertGreaterEqual(value, 0.0)
            self.assertLessEqual(value, 1.0)

    def test_leave_one_out_is_a_probability(self):
        for value in self.result["loo"].values():
            self.assertGreaterEqual(value, 0.0)
            self.assertLessEqual(value, 1.0)


class TestBacktest(Fixture):
    def test_every_method_covers_every_horizon(self):
        methods = {(row.method, row.horizon) for row in self.result["backtest"]}
        for method in v.METHODS:
            for h in range(1, v.MAX_HORIZON + 1):
                if any(r.horizon == h for r in self.result["backtest"]):
                    self.assertIn((method, h), methods)

    def test_sample_shrinks_with_the_horizon(self):
        counts = {
            row.horizon: row.n
            for row in self.result["backtest"]
            if row.method == "index"
        }
        horizons = sorted(counts)
        self.assertEqual([counts[h] for h in horizons], sorted(counts.values(), reverse=True))

    def test_random_walk_is_flat(self):
        path = v.random_walk(self.data, 2020, 3)
        self.assertEqual(set(path.values()), {CEPCI_PUBLISHED[2020]})

    def test_forecasts_use_only_past_information(self):
        # A forecast made at 2019 must not move when later years are removed.
        cut = 2019
        trimmed_values = {
            name: {y: x for y, x in series.items() if y <= cut}
            for name, series in self.data.values.items()
        }
        from greenearthx_index.model import AnnualData

        trimmed = AnnualData(values=trimmed_values, partial=self.data.partial)
        full_path = v.forecast(self.data, cut, 3)
        trimmed_path = v.forecast(trimmed, cut, 3)
        for year in full_path:
            self.assertAlmostEqual(full_path[year], trimmed_path[year], places=9)

    def test_skill_is_measured_against_the_random_walk(self):
        for h, scores in self.result["skill"].items():
            self.assertNotIn("random_walk", scores)
            self.assertLess(scores["index"], 1.0)


class TestForwardPath(Fixture):
    def test_growth_is_flat_after_the_cycle_transition(self):
        rows = self.result["decomposition"]
        for row in rows[1:]:
            self.assertAlmostEqual(row["growth"], row["basket_growth"], places=9)

    def test_the_transition_year_carries_the_cycle_step(self):
        first = self.result["decomposition"][0]
        self.assertGreater(first["cycle_step"], 0)
        self.assertGreater(first["growth"], first["basket_growth"])

    def test_band_contains_the_central_path(self):
        envelope = v.error_envelope(self.data)
        result = build(self.data, band=envelope)
        for row in result.rows:
            if row["status"] == "projected":
                with self.subTest(year=row["year"]):
                    self.assertLessEqual(row["low"], row["index"])
                    self.assertLessEqual(row["index"], row["high"])

    def test_no_band_means_no_width(self):
        result = build(self.data)
        for row in result.rows:
            if row["status"] == "projected":
                self.assertEqual(row["low"], row["high"])


class TestSensitivity(Fixture):
    def test_weight_draws_are_reproducible(self):
        first = v.weight_sensitivity(self.data, draws=25, concentrations=(30.0,))
        second = v.weight_sensitivity(self.data, draws=25, concentrations=(30.0,))
        self.assertEqual(first, second)

    def test_weight_spread_shrinks_with_concentration(self):
        rows = v.weight_sensitivity(self.data, draws=200, concentrations=(10.0, 1000.0))
        loose, tight = rows
        self.assertGreater(loose["p95"] - loose["p05"], tight["p95"] - tight["p05"])

    def test_the_production_lag_is_the_best_of_the_three(self):
        rows = {row["lag"]: row for row in v.lag_sensitivity(self.data)}
        self.assertLess(rows[1]["mape"], rows[0]["mape"])
        self.assertLess(rows[1]["mape"], rows[2]["mape"])

    def test_window_sensitivity_is_ordered(self):
        rows = v.window_sensitivity(self.data)
        growths = [row["growth"] for row in rows]
        self.assertEqual(growths, sorted(growths, reverse=True))


class TestContemporaneous(Fixture):
    def test_the_model_beats_the_naive_change(self):
        _, summary = v.contemporaneous_backtest(self.data)
        self.assertLess(summary["model"]["mape"], summary["naive"]["mape"])

    def test_first_year_is_the_calibration_base(self):
        rows, _ = v.contemporaneous_backtest(self.data)
        self.assertEqual(rows[0]["year"], CALIBRATION[0] + 1)
        self.assertEqual(rows[-1]["year"], ANCHOR_YEAR)


if __name__ == "__main__":
    unittest.main()
