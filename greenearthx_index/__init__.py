"""GreenEarthX Index: a forecastable plant-cost escalation index on the CEPCI scale.

Public API
----------
build(annual, ...)      construct the index, run the control backtest, project forward
project(...)            forward years of the base/low/high band
read_pinned(path)       load a pinned annual-series file
fetch_annual(...)       refresh the factor series from BLS and EIA

The index is defined in
"Escalation Rate for Chemical Engineering Process Plant" (GreenEarthX, 2026-10-07).
"""

from .constants import (
    ANCHOR_VALUE,
    ANCHOR_YEAR,
    BETA,
    CALIBRATION,
    CEPCI_PUBLISHED,
    CYCLE,
    FACTORS,
    HORIZON,
    SUB_INDEX_WEIGHTS,
    WEIGHTS,
)
from .model import IndexResult, build, project
from .locations import escalate_local, factor_for
from .sources import fetch_annual, read_pinned, write_pinned

__all__ = [
    "ANCHOR_VALUE",
    "ANCHOR_YEAR",
    "BETA",
    "CALIBRATION",
    "CEPCI_PUBLISHED",
    "CYCLE",
    "FACTORS",
    "HORIZON",
    "SUB_INDEX_WEIGHTS",
    "WEIGHTS",
    "IndexResult",
    "build",
    "project",
    "escalate_local",
    "factor_for",
    "fetch_annual",
    "read_pinned",
    "write_pinned",
]

__version__ = "1.0.0"
