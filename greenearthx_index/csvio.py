"""Writers for the published artefacts.

Two files are produced:
  greenearthx_index.csv   full series with the band, the status, the published
                          CEPCI alongside and, separately, the derived 2025
                          reference level, for humans and for charts
  cepci_extended.csv      year,cepci only, the two-column shape that any cost
                          model escalates with: value = cost * G(target) / G(source)

The two reference columns are kept apart on purpose. ``cepci_published`` carries
a CEPCI value only where the publisher has published one, which is 2024 and
earlier. ``cepci_reference`` carries the 2025 level implied by the publisher's
stated +1.6% rate; it is derived, not published, and it is never placed in the
published column.
"""

from __future__ import annotations

import csv
import pathlib

from .constants import (
    CEPCI_SUB_INDICES,
    CYCLE,
    FACTORS,
    LOCATION_FACTOR_BASIS,
    LOCATION_FACTOR_SOURCE,
    LOCATION_FACTORS,
    SUB_INDEX_WEIGHTS,
)
from .model import AnnualData, IndexResult

SERIES_COLUMNS = ["year", "index", "low", "high", "status", "cepci_published", "cepci_reference"]


def write_series(result: IndexResult, path: str | pathlib.Path) -> pathlib.Path:
    path = pathlib.Path(path)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(SERIES_COLUMNS)
        for row in result.rows:
            writer.writerow(
                [
                    row["year"],
                    f"{row['index']:.1f}",
                    f"{row['low']:.1f}",
                    f"{row['high']:.1f}",
                    row["status"],
                    row.get("cepci_published", ""),
                    row.get("cepci_reference", ""),
                ]
            )
    return path


def write_two_column(result: IndexResult, path: str | pathlib.Path) -> pathlib.Path:
    """Write the two-column year/value table a consumer escalates with."""
    path = pathlib.Path(path)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["year", "cepci"])
        for row in result.rows:
            writer.writerow([row["year"], f"{row['index']:.1f}"])
    return path


def write_weights(path: str | pathlib.Path) -> pathlib.Path:
    """The weight table: which CEPCI category feeds which factor series."""
    path = pathlib.Path(path)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "factor",
                "series_id",
                "title",
                "provider",
                "cepci_2002_categories",
                "weight_raw",
                "weight_normalised",
            ]
        )
        raw_total = sum(spec["weight"] for spec in SUB_INDEX_WEIGHTS.values())
        for name, spec in SUB_INDEX_WEIGHTS.items():
            writer.writerow(
                [
                    name,
                    spec["series_id"],
                    spec["title"],
                    spec["provider"],
                    " + ".join(spec["categories"]),
                    f"{spec['weight']:.4f}",
                    f"{spec['weight'] / raw_total:.4f}",
                ]
            )
    return path


def write_sub_indices(path: str | pathlib.Path) -> pathlib.Path:
    """CEPCI's four published sub-indices and their 2002 shares."""
    path = pathlib.Path(path)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["sub_index", "weight_2002", "used_by_this_index"])
        for name, weight in CEPCI_SUB_INDICES.items():
            writer.writerow([name, f"{weight:.3f}", "yes" if name != "equipment" else "yes (split into 4 factors)"])
    return path


def write_levels(data: AnnualData, path: str | pathlib.Path) -> pathlib.Path:
    """The raw annual factor levels behind the index, for audit."""
    path = pathlib.Path(path)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["year", *FACTORS, CYCLE, "partial"])
        for year in sorted(data.values[CYCLE]):
            writer.writerow(
                [year]
                + [f"{data.values[name][year]:.4f}" for name in FACTORS]
                + [f"{data.values[CYCLE][year]:.4f}"]
                + [1 if data.partial.get(year) else 0]
            )
    return path


def write_location_factors(path: str | pathlib.Path) -> pathlib.Path:
    """The location-factor table, with its basis and its source."""
    path = pathlib.Path(path)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["region", "location", "factor", "basis", "source"])
        for row in LOCATION_FACTORS:
            writer.writerow(
                [
                    row["region"],
                    row["location"],
                    f"{row['factor']:.2f}",
                    LOCATION_FACTOR_BASIS,
                    LOCATION_FACTOR_SOURCE,
                ]
            )
    return path
