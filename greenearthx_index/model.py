"""Construction of the GreenEarthX index, its control backtest, and its projection."""

from __future__ import annotations

from dataclasses import dataclass, field

from .constants import (
    ANCHOR_VALUE,
    ANCHOR_YEAR,
    BASE_YEAR,
    BETA,
    CALIBRATION,
    CEPCI_PUBLISHED,
    CEPCI_REFERENCE,
    CYCLE,
    FACTORS,
    HORIZON,
    TREND_WINDOW,
    WEIGHTS,
)


@dataclass(frozen=True)
class AnnualData:
    """Annual means of the factor series.

    values : {factor: {year: value}}, factors are the six basket names plus "brent"
    partial: {year: True} for years that are still incomplete
    """

    values: dict[str, dict[int, float]]
    partial: dict[int, bool] = field(default_factory=dict)

    @property
    def latest(self) -> int:
        return max(self.values[CYCLE])

    @property
    def last_complete(self) -> int:
        return max(y for y in self.values[CYCLE] if not self.partial.get(y, False))

    def year(self, factor: str, year: int) -> float:
        return self.values[factor][year]


@dataclass
class IndexResult:
    beta_check: float
    mad: float
    max_dev: float
    max_dev_year: int
    basket_growth: float
    growth_low: float
    growth_high: float
    last_complete: int
    latest: int
    brent_latest: float
    rows: list[dict] = field(default_factory=list)

    def values(self) -> dict[int, float]:
        return {row["year"]: row["index"] for row in self.rows}

    def row(self, year: int) -> dict:
        for item in self.rows:
            if item["year"] == year:
                return item
        raise KeyError(year)


def basket(data: AnnualData, weights: dict[str, float] | None = None) -> dict[int, float]:
    """Weighted input basket, rebased so that basket[BASE_YEAR] == 1.

    ``weights`` defaults to the published CEPCI 2002 shares. A different weight
    vector is accepted so that the sensitivity study can perturb them without
    touching module state.
    """
    weights = WEIGHTS if weights is None else weights
    years = sorted(data.values[CYCLE])
    raw = {
        y: sum(w * data.values[f][y] / data.values[f][BASE_YEAR] for f, w in weights.items())
        for y in years
    }
    base = raw[BASE_YEAR]
    return {y: v / base for y, v in raw.items()}


def cycle_term(data: AnnualData, year: int, lag: int = 1) -> float:
    """Lagged Brent change against the calibration baseline.

    The base year is zero by definition, which is how the reference paper
    reports it (Table 9): x(2013) = 0. ``lag`` is exposed so the sensitivity
    study can test 0, 1 and 2 years.
    """
    if year == BASE_YEAR:
        return 0.0
    return data.values[CYCLE][year - lag] / data.values[CYCLE][BASE_YEAR] - 1


def raw_index(data: AnnualData, year: int) -> float:
    """Index value on the 2013 baseline, before the join with CEPCI."""
    return (
        CEPCI_PUBLISHED[BASE_YEAR]
        * basket(data)[year]
        * (1 + BETA * cycle_term(data, year))
    )


def calibrate(data: AnnualData) -> float:
    """Recompute beta on the frozen calibration window, as a control.

    Returns the fitted coefficient. It should land within about 0.001 of the
    frozen BETA; a larger gap means the input series changed meaning (revised
    definition, rebased index) and the model must be re-examined.
    """
    num = 0.0
    den = 0.0
    for year in CALIBRATION:
        x = cycle_term(data, year)
        r = (CEPCI_PUBLISHED[year] / CEPCI_PUBLISHED[BASE_YEAR]) / basket(data)[year] - 1
        num += x * r
        den += x * x
    return num / den


def project(
    data: AnnualData,
    horizon: int = HORIZON,
    scale: float = 1.0,
    band: dict[int, float] | None = None,
) -> dict[str, dict[int, float]]:
    """Forward path of the central case, with an optional error envelope.

    The central path grows the basket at its own trend, holds Brent at the
    latest annual mean, and keeps the cycle term constant from the first
    projected year onward. ``band`` maps a horizon (years after the last
    measured year) to a half-width as a fraction of the central value, and is
    what turns the path into a low and high case. Without a band the three
    series coincide.

    The band is not a judgement here: it is measured on the rule's own
    historical forecast errors (see ``validation.error_envelope``).
    """
    g = _trend(data)
    fuel = data.values[CYCLE][data.latest]
    baseline = data.values[CYCLE][BASE_YEAR]
    brent_factor = 1 + BETA * (fuel / baseline - 1)

    b = basket(data)[data.latest]
    base: dict[int, float] = {}
    for year in range(data.latest + 1, horizon + 1):
        b *= 1 + g
        base[year] = CEPCI_PUBLISHED[BASE_YEAR] * b * brent_factor * scale

    out = {"base": base, "low": dict(base), "high": dict(base)}
    if band:
        for year, value in base.items():
            half = band.get(year - data.latest, 0.0)
            out["low"][year] = value * (1 - half)
            out["high"][year] = value * (1 + half)
    return out


def _trend(data: AnnualData) -> float:
    last = data.last_complete
    b = basket(data)
    return (b[last] / b[last - TREND_WINDOW]) ** (1 / TREND_WINDOW) - 1


def build(data: AnnualData, horizon: int = HORIZON, band: dict[int, float] | None = None) -> IndexResult:
    """Build the full series: published CEPCI, measured extension, projection."""
    if ANCHOR_YEAR not in data.values[CYCLE]:
        raise ValueError(f"annual data must cover the anchor year {ANCHOR_YEAR}")

    scale = ANCHOR_VALUE / raw_index(data, ANCHOR_YEAR)
    beta_check = calibrate(data)

    deviations = [
        (raw_index(data, y) / CEPCI_PUBLISHED[y] - 1, y) for y in CALIBRATION
    ]
    mad = sum(abs(d) for d, _ in deviations) / len(deviations)
    worst = max(deviations, key=lambda item: abs(item[0]))

    rows = []
    for year in sorted(CEPCI_PUBLISHED):
        value = CEPCI_PUBLISHED[year]
        rows.append(
            {
                "year": year,
                "index": value,
                "low": value,
                "high": value,
                "status": "published",
                "cepci_published": f"{value:.1f}",
                "cepci_reference": "",
            }
        )

    for year in range(ANCHOR_YEAR + 1, data.latest + 1):
        value = raw_index(data, year) * scale
        # No CEPCI level is published after the anchor year. Where the publisher
        # stated a rate (2025), the level it implies is carried in a separate
        # column, never in "cepci_published", so a derived number is never
        # labelled as a published one.
        reference = CEPCI_REFERENCE.get(year, {}).get("value")
        rows.append(
            {
                "year": year,
                "index": value,
                "low": value,
                "high": value,
                "status": "measured",
                "cepci_published": "",
                "cepci_reference": "" if reference is None else f"{reference:.1f}",
            }
        )

    projected = project(data, horizon=horizon, scale=scale, band=band)
    for year in range(data.latest + 1, horizon + 1):
        rows.append(
            {
                "year": year,
                "index": projected["base"][year],
                "low": projected["low"][year],
                "high": projected["high"][year],
                "status": "projected",
                "cepci_published": "",
                "cepci_reference": "",
            }
        )

    g = _trend(data)
    first_half = (band or {}).get(1, 0.0)
    return IndexResult(
        beta_check=beta_check,
        mad=mad,
        max_dev=worst[0],
        max_dev_year=worst[1],
        basket_growth=g,
        growth_low=g * (1 - first_half),
        growth_high=g * (1 + first_half),
        last_complete=data.last_complete,
        latest=data.latest,
        brent_latest=data.values[CYCLE][data.latest],
        rows=rows,
    )
