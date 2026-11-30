"""Data acquisition: BLS input-basket series and the EIA Brent series.

Both sources are US government publications, free to use and redistribute, and
both are reachable without an API key. The module can also read a pinned copy of
the annual series, which is what the tests use and what a published release
should ship, so a rebuild does not silently change under a data revision.
"""

from __future__ import annotations

import csv
import json
import pathlib
import re
import urllib.request

from .constants import CYCLE, FACTORS, SUB_INDEX_WEIGHTS, CYCLE_SOURCE
from .model import AnnualData

BLS_API = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
PULL_WINDOWS = ((2013, 2022), (2017, 2026))   # the public API caps a pull at 10 years
PINNED_COLUMNS = ["year", *FACTORS, CYCLE, "partial"]


def _get(url: str, timeout: int = 90) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "greenearthx-index/1.0"})
    return urllib.request.urlopen(request, timeout=timeout).read()


def fetch_bls() -> tuple[dict[str, dict[tuple[int, int], float]], dict[int, int]]:
    """Monthly observations for the six basket series.

    Returns (observations, month_counts). Raises on any API refusal so a partial
    pull is never mistaken for a complete one.
    """
    series_ids = [spec["series_id"] for spec in SUB_INDEX_WEIGHTS.values()]
    by_id = {spec["series_id"]: name for name, spec in SUB_INDEX_WEIGHTS.items()}
    observations: dict[str, dict[tuple[int, int], float]] = {name: {} for name in by_id.values()}

    for start, end in PULL_WINDOWS:
        body = json.dumps(
            {"seriesid": series_ids, "startyear": str(start), "endyear": str(end)}
        ).encode()
        request = urllib.request.Request(
            BLS_API, data=body, headers={"Content-Type": "application/json"}
        )
        payload = json.loads(urllib.request.urlopen(request, timeout=90).read().decode())
        if payload.get("status") != "REQUEST_SUCCEEDED":
            raise RuntimeError(f"BLS API refused the request: {payload.get('message')}")
        for series in payload["Results"]["series"]:
            name = by_id[series["seriesID"]]
            for obs in series["data"]:
                period = obs["period"]
                if period.startswith("M") and period != "M13":
                    observations[name][(int(obs["year"]), int(period[1:]))] = float(obs["value"])

    # Months observed per year, taking the weakest series so a year is only
    # treated as complete when every series covers all twelve months.
    months: dict[int, int] = {}
    for obs in observations.values():
        per_year: dict[int, set[int]] = {}
        for (year, month) in obs:
            per_year.setdefault(year, set()).add(month)
        for year, seen in per_year.items():
            months[year] = min(months.get(year, 12), len(seen))
    return observations, months


def fetch_brent() -> dict[int, float]:
    """Annual mean of the Europe Brent spot price, from the public EIA page."""
    html = _get(CYCLE_SOURCE).decode("utf-8", "ignore")
    rows = re.findall(
        r"<td class='B6'>&nbsp;&nbsp;(\d{4}) \w{3}-\s*\d+ to .*?</td>"
        r"((?:\s*<td class='B3'>[^<]*</td>)+)",
        html,
    )
    if not rows:
        raise RuntimeError("EIA page layout changed: no weekly rows parsed")
    buckets: dict[int, list[float]] = {}
    for year, cells in rows:
        values = [float(v) for v in re.findall(r"<td class='B3'>([\d.]+)</td>", cells)]
        if values:
            buckets.setdefault(int(year), []).append(sum(values) / len(values))
    return {year: sum(values) / len(values) for year, values in buckets.items()}


def annualise(observations: dict[str, dict[tuple[int, int], float]]) -> dict[str, dict[int, float]]:
    """Reduce monthly observations to the annual mean of the twelve readings."""
    out = {}
    for name, obs in observations.items():
        buckets: dict[int, list[float]] = {}
        for (year, _), value in obs.items():
            buckets.setdefault(year, []).append(value)
        out[name] = {year: sum(v) / len(v) for year, v in buckets.items()}
    return out


def fetch_annual() -> AnnualData:
    """Refresh every factor series from its public source."""
    observations, months = fetch_bls()
    values = annualise(observations)
    brent = fetch_brent()
    values[CYCLE] = brent

    years = sorted(set.intersection(*(set(v) for v in values.values())))
    values = {name: {y: v[y] for y in years} for name, v in values.items()}
    partial = {y: months.get(y, 0) < 12 for y in years}
    return AnnualData(values=values, partial=partial)


def write_pinned(data: AnnualData, path: str | pathlib.Path) -> pathlib.Path:
    """Write the annual series to CSV, which becomes the pinned data vintage."""
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(PINNED_COLUMNS)
        for year in sorted(data.values[CYCLE]):
            writer.writerow(
                [year]
                + [f"{data.values[name][year]:.4f}" for name in FACTORS]
                + [f"{data.values[CYCLE][year]:.4f}"]
                + [1 if data.partial.get(year) else 0]
            )
    return path


def read_pinned(path: str | pathlib.Path) -> AnnualData:
    """Read a pinned annual-series file."""
    path = pathlib.Path(path)
    values: dict[str, dict[int, float]] = {name: {} for name in [*FACTORS, CYCLE]}
    partial: dict[int, bool] = {}
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            year = int(row["year"])
            for name in [*FACTORS, CYCLE]:
                values[name][year] = float(row[name])
            partial[year] = bool(int(row.get("partial", 0)))
    return AnnualData(values=values, partial=partial)
