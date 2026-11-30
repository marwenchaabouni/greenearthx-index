"""Location factors: use the index outside its US Gulf Coast basis.

The index itself stays on a United States basis. A cost in another location is
the escalated US cost multiplied by the location factor for that location:

    cost_local(target year, location)
        = cost_US(source year) * G(target) / G(source) * LF(location)

The factors are indicative relative construction costs, taken from a published
source and listed in ``constants.LOCATION_FACTORS``. They are an input, not a
result of the model. See ``sources/location-factors.md`` for the caveats: they
move with exchange rates and local practice, and a project-specific value
should replace them where one exists.
"""

from __future__ import annotations

from .constants import LOCATION_FACTORS, LOCATION_FACTOR_BASIS, LOCATION_FACTOR_SOURCE
from .model import AnnualData, build

__all__ = [
    "LOCATION_FACTORS",
    "LOCATION_FACTOR_BASIS",
    "LOCATION_FACTOR_SOURCE",
    "names",
    "factor_for",
    "escalate_local",
]


def names() -> list[str]:
    """Every location in the shipped table, in table order."""
    return [row["location"] for row in LOCATION_FACTORS]


def factor_for(location: str) -> float:
    """The location factor for a location, or a clear error listing the table."""
    for row in LOCATION_FACTORS:
        if row["location"] == location:
            return row["factor"]
    raise KeyError(
        f"unknown location {location!r}; known locations: {', '.join(names())}"
    )


def escalate_local(
    cost: float,
    source_year: int,
    target_year: int,
    location: str,
    data: AnnualData,
    band: dict[int, float] | None = None,
) -> float:
    """Escalate a US-basis cost to a target year and a target location."""
    result = build(data, horizon=max(target_year, source_year), band=band)
    index = {row["year"]: row["index"] for row in result.rows}
    return cost * index[target_year] / index[source_year] * factor_for(location)
