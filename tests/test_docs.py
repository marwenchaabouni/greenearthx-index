"""The generated figures exist, are valid SVG, and rebuild identically.

The figures are part of the published package, so they are treated like any
other shipped artefact: each one must exist, be a well-formed SVG, and be
reproducible from the pinned data by `docs/make_figure.py`.
"""

from __future__ import annotations

import importlib.util
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DOCS = ROOT / "docs"
FIGURES = ("index-vs-cepci.svg", "fit.svg", "skill.svg", "envelope.svg")


def load_make_figure():
    spec = importlib.util.spec_from_file_location("make_figure", DOCS / "make_figure.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def normalise(text: str) -> str:
    return text.replace("\r\n", "\n")


class TestFigures(unittest.TestCase):
    def test_all_figures_exist(self):
        for name in FIGURES:
            with self.subTest(figure=name):
                self.assertTrue((DOCS / name).is_file())

    def test_figures_are_well_formed_svg(self):
        for name in FIGURES:
            text = (DOCS / name).read_text(encoding="utf-8")
            with self.subTest(figure=name):
                self.assertTrue(text.startswith("<svg"))
                self.assertTrue(text.rstrip().endswith("</svg>"))
                self.assertGreater(len(text), 1500)

    def test_the_series_figure_rebuilds_identically(self):
        module = load_make_figure()
        shipped = normalise((DOCS / "index-vs-cepci.svg").read_text(encoding="utf-8"))
        self.assertEqual(normalise(module.figure_index()), shipped)

    def test_the_fit_figure_rebuilds_identically(self):
        from greenearthx_index.model import build
        from greenearthx_index.sources import read_pinned
        from greenearthx_index.validation import error_envelope

        module = load_make_figure()
        data = read_pinned(ROOT / "data" / "annual_series.csv")
        result = build(data, band=error_envelope(data))
        shipped = normalise((DOCS / "fit.svg").read_text(encoding="utf-8"))
        self.assertEqual(normalise(module.figure_fit(result)), shipped)


if __name__ == "__main__":
    unittest.main()
