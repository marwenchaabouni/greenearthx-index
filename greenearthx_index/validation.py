"""Validation of the index against published CEPCI and against naive benchmarks.

Everything here is deterministic and offline: it runs on the pinned annual
series and the published CEPCI table, so a result reported in the paper can be
recomputed byte for byte with ``python paper/make_paper.py``.

Design
------
Two questions are asked separately.

*Goodness of fit.* Does the two-factor structure explain the published CEPCI
over the calibration window? Reported as MAD, MAPE, RMSE, bias, R-squared and
the per-year residual.

*Forecasting skill.* Would the rule have worked if it had been run in the past?
The rule is re-executed at a sequence of origins with only the information
available then (expanding calibration, expanding trend window), each forecast is
anchored on the last published value at that origin, and the result is scored
against four naive benchmarks at every horizon from one to six years.

A separate block measures how sensitive the answer is to the three judgement
calls in the model: the weight vector, the trend window and the cycle lag, plus
the empirical coverage of the published band.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from .constants import (
    ANCHOR_YEAR,
    BAND_FUEL_HIGH,
    BAND_FUEL_LOW,
    BAND_GROWTH_CAP,
    BAND_GROWTH_STEP,
    BASE_YEAR,
    BETA,
    CALIBRATION,
    CEPCI_PUBLISHED,
    CYCLE,
    TREND_WINDOW,
    WEIGHTS,
)
from .model import AnnualData, basket, cycle_term

# Default designs. The paper reports these, so they are fixed here rather than
# passed in from the paper generator.
FIRST_ORIGIN = 2018
LAST_ORIGIN = 2024           # last year with a published CEPCI to score against
MAX_HORIZON = 6              # 2018 + 6 = 2024, the furthest the sample reaches
WEIGHT_DRAWS = 2000
WEIGHT_SEED = 20261130
WEIGHT_CONCENTRATIONS = (10.0, 30.0, 100.0, 300.0, 1000.0)
TREND_WINDOWS = (5, 8, 10, 12)
CYCLE_LAGS = (0, 1, 2)


# --------------------------------------------------------------------------
# metrics


def metrics(pairs: list[tuple[float, float]]) -> dict[str, float]:
    """Error statistics for a list of (forecast, actual) pairs."""
    if not pairs:
        return {"n": 0}
    errors = [f - a for f, a in pairs]
    n = len(pairs)
    return {
        "n": n,
        "me": sum(errors) / n,
        "mae": sum(abs(e) for e in errors) / n,
        "mape": sum(abs(e) / a for (f, a), e in zip(pairs, errors)) / n,
        "rmse": math.sqrt(sum(e * e for e in errors) / n),
        "max_abs": max(abs(e) for e in errors),
        "max_rel": max(abs(e) / a for (f, a), e in zip(pairs, errors)),
    }


def r_squared(pairs: list[tuple[float, float]]) -> float:
    actual = [a for _, a in pairs]
    mean = sum(actual) / len(actual)
    sse = sum((f - a) ** 2 for f, a in pairs)
    sst = sum((a - mean) ** 2 for a in actual)
    return 1.0 - sse / sst


def correlation(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    return sxy / math.sqrt(sxx * syy)


def ranks(values: list[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda i: values[i])
    out = [0.0] * len(values)
    for position, index in enumerate(order):
        out[index] = float(position + 1)
    return out


def spearman(xs: list[float], ys: list[float]) -> float:
    return correlation(ranks(xs), ranks(ys))


# --------------------------------------------------------------------------
# the rule, generalised so it can be run at any origin


def fit_beta(data: AnnualData, years: list[int], lag: int = 1,
             weights: dict[str, float] | None = None) -> float:
    """Re-estimate the cycle coefficient on a window, no intercept."""
    weights = WEIGHTS if weights is None else weights
    b = basket(data, weights)
    first = min(data.values[CYCLE])
    num = den = 0.0
    for year in years:
        if year - lag < first:
            continue
        x = data.values[CYCLE][year - lag] / data.values[CYCLE][BASE_YEAR] - 1
        r = (CEPCI_PUBLISHED[year] / CEPCI_PUBLISHED[BASE_YEAR]) / b[year] - 1
        num += x * r
        den += x * x
    return num / den


def _raw(data: AnnualData, year: int, weights, beta: float, lag: int) -> float:
    return (
        CEPCI_PUBLISHED[BASE_YEAR]
        * basket(data, weights)[year]
        * (1 + beta * cycle_term(data, year, lag))
    )


def trend_growth(data: AnnualData, origin: int, window: int = TREND_WINDOW,
                 weights: dict[str, float] | None = None) -> float:
    """Basket growth per year, on as much history as the origin allows."""
    b = basket(data, weights)
    first = min(b)
    span = min(window, origin - first)
    return (b[origin] / b[origin - span]) ** (1 / span) - 1


def forecast(
    data: AnnualData,
    origin: int,
    horizon: int = MAX_HORIZON,
    *,
    weights: dict[str, float] | None = None,
    beta: float = BETA,
    lag: int = 1,
    window: int = TREND_WINDOW,
    growth: float | None = None,
    fuel_mult: float = 1.0,
    anchor: int | None = None,
) -> dict[int, float]:
    """Values this rule would produce for years origin+1 .. origin+horizon.

    ``origin`` is the last year with data at the forecaster's disposal and
    ``anchor`` the year whose value is taken as given. They are the same in a
    backtest, where the origin year's CEPCI is published. They differ when
    projecting past the last open year: the anchor stays at 2024 and the origin
    is the last measured year. Brent is held at the origin annual mean onward.
    """
    weights = WEIGHTS if weights is None else weights
    anchor = origin if anchor is None else anchor
    b = basket(data, weights)
    g = trend_growth(data, origin, window, weights) if growth is None else growth
    brent = data.values[CYCLE]
    factor = brent[origin] * fuel_mult / brent[BASE_YEAR] - 1
    scale = CEPCI_PUBLISHED[anchor] / _raw(data, anchor, weights, beta, lag)

    return {
        year: scale
        * CEPCI_PUBLISHED[BASE_YEAR]
        * b[origin]
        * (1 + g) ** (year - origin)
        * (1 + beta * factor)
        for year in range(origin + 1, origin + horizon + 1)
    }


def error_envelope(
    data: AnnualData,
    floor: float = 0.05,
    safety: float = 1.0,
    max_horizon: int = MAX_HORIZON,
    exclude_origins: tuple[int, ...] = (),
) -> dict[int, float]:
    """Half-width of the published band, measured on the rule's own errors.

    For every horizon the envelope is the largest relative forecast error the
    rule made in the backtest, made monotone in the horizon (a one-year band
    wider than a three-year band would be incoherent) and extended past the
    observed horizon with a square-root growth, the usual scaling of cumulative
    forecast error. ``floor`` keeps a pathological sample from producing a band
    narrower than 5 per cent. ``exclude_origins`` supports the normal-times
    variant that drops the 2020 origin, whose one-year error is the 2021
    supply shock.
    """
    errors = backtest_errors(data)
    widths: dict[int, float] = {}
    running = 0.0
    for h in range(1, max_horizon + 1):
        values = [abs(e) for origin, e in errors.get(h, []) if origin not in exclude_origins]
        if values:
            running = max(running, max(values))
        widths[h] = max(running, floor) * safety

    last = max(widths)
    for h in range(last + 1, last + 12):
        widths[h] = widths[last] * math.sqrt(h / last)
    return widths


def envelope_loo(data: AnnualData, floor: float = 0.05) -> dict[int, float]:
    """Leave-one-origin-out coverage of the envelope rule.

    For each horizon, rebuild the envelope without one origin and ask whether
    that origin's error falls inside it. This is the closest thing to an
    out-of-sample check the sample allows, and its ceiling is (n-1)/n.
    """
    errors = backtest_errors(data)
    out = {}
    for h, pairs in errors.items():
        if len(pairs) < 2:
            continue
        hits = 0
        for index in range(len(pairs)):
            rest = [abs(e) for position, (_, e) in enumerate(pairs) if position != index]
            running = 0.0
            for horizon in range(1, h + 1):
                if errors.get(horizon):
                    running = max(running, max(
                        abs(e) for position, (_, e) in enumerate(errors[horizon])
                        if not (horizon == h and position == index)
                    ))
            hits += abs(pairs[index][1]) <= max(running, floor)
        out[h] = hits / len(pairs)
    return out


# --------------------------------------------------------------------------
# benchmark models


def random_walk(data: AnnualData, origin: int, horizon: int = MAX_HORIZON) -> dict[int, float]:
    """No change: the last published value carried forward."""
    return {year: CEPCI_PUBLISHED[origin] for year in range(origin + 1, origin + horizon + 1)}


def drift(data: AnnualData, origin: int, horizon: int = MAX_HORIZON,
          window: int = TREND_WINDOW) -> dict[int, float]:
    """Geometric mean growth of published CEPCI over the available window."""
    first = min(CEPCI_PUBLISHED)
    span = min(window, origin - first)
    g = (CEPCI_PUBLISHED[origin] / CEPCI_PUBLISHED[origin - span]) ** (1 / span) - 1
    return {
        year: CEPCI_PUBLISHED[origin] * (1 + g) ** (year - origin)
        for year in range(origin + 1, origin + horizon + 1)
    }


def log_trend(data: AnnualData, origin: int, horizon: int = MAX_HORIZON,
              window: int = TREND_WINDOW) -> dict[int, float]:
    """Ordinary least squares on log CEPCI over the available window."""
    first = min(CEPCI_PUBLISHED)
    span = min(window, origin - first)
    years = list(range(origin - span, origin + 1))
    ys = [math.log(CEPCI_PUBLISHED[y]) for y in years]
    n = len(years)
    mx = sum(years) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in years)
    sxy = sum((x - mx) * (y - my) for x, y in zip(years, ys))
    slope = sxy / sxx
    intercept = my - slope * mx
    return {
        year: math.exp(intercept + slope * year)
        for year in range(origin + 1, origin + horizon + 1)
    }


METHODS = ("index", "index_no_cycle", "random_walk", "drift", "log_trend")


def _method_paths(data: AnnualData, origin: int, horizon: int) -> dict[str, dict[int, float]]:
    """All five methods at one origin, each using only information up to origin."""
    window = [y for y in CALIBRATION if y <= origin]
    beta_fit = fit_beta(data, window, lag=1) if len(window) > 2 else BETA
    return {
        "index": forecast(data, origin, horizon, beta=beta_fit),
        "index_no_cycle": forecast(data, origin, horizon, beta=0.0),
        "random_walk": random_walk(data, origin, horizon),
        "drift": drift(data, origin, horizon),
        "log_trend": log_trend(data, origin, horizon),
    }


# --------------------------------------------------------------------------
# studies


def contemporaneous_backtest(
    data: AnnualData,
    years: list[int] | None = None,
) -> tuple[list[dict], dict[str, dict[str, float]]]:
    """The paper's construction: rolling beta, same-year input factors.

    Each year is predicted with that year's own basket and its own lagged
    Brent, with beta refitted on the years before it. This measures model
    misspecification, not forecasting skill, and it is reported separately for
    that reason. The random-walk comparator is the naive one-year change.
    """
    years = list(range(BASE_YEAR + 1, ANCHOR_YEAR + 1)) if years is None else years
    rows = []
    for year in years:
        window = [y for y in CALIBRATION if y < year]
        beta = fit_beta(data, window) if len(window) > 2 else BETA
        modelled = _raw(data, year, WEIGHTS, beta, 1)
        actual = CEPCI_PUBLISHED[year]
        rows.append(
            {
                "year": year,
                "actual": actual,
                "modelled": modelled,
                "error_pct": modelled / actual - 1,
                "naive_pct": actual / CEPCI_PUBLISHED[year - 1] - 1,
            }
        )
    model = metrics([(r["modelled"], r["actual"]) for r in rows])
    naive = metrics([(CEPCI_PUBLISHED[r["year"] - 1], r["actual"]) for r in rows])
    return rows, {"model": model, "naive": naive}


def legacy_band_coverage(data: AnnualData) -> dict[int, float]:
    """Coverage of the judgement band shipped before the calibration.

    Kept because the paper reports the defect that motivated the switch to a
    measured band: growth +/- 2 points and fuel x 0.75 / x 1.25.
    """
    errors = backtest_errors(data)
    covered: dict[int, list[bool]] = {h: [] for h in errors}
    for origin in range(FIRST_ORIGIN, LAST_ORIGIN + 1):
        horizon = min(MAX_HORIZON, LAST_ORIGIN - origin)
        if horizon < 1:
            continue
        g = trend_growth(data, origin)
        low = forecast(data, origin, horizon, growth=g - BAND_GROWTH_STEP, fuel_mult=BAND_FUEL_LOW)
        high = forecast(
            data, origin, horizon,
            growth=min(g + BAND_GROWTH_STEP, BAND_GROWTH_CAP),
            fuel_mult=BAND_FUEL_HIGH,
        )
        for h in range(1, horizon + 1):
            target = origin + h
            covered[h].append(low[target] <= CEPCI_PUBLISHED[target] <= high[target])
    return {h: sum(bits) / len(bits) for h, bits in covered.items() if bits}


@dataclass
class BacktestRow:
    method: str
    horizon: int
    n: int
    me: float
    mae: float
    mape: float
    rmse: float
    max_rel: float


def rolling_backtest(
    data: AnnualData,
    first_origin: int = FIRST_ORIGIN,
    last_origin: int = LAST_ORIGIN,
    max_horizon: int = MAX_HORIZON,
) -> tuple[list[BacktestRow], dict[int, list[tuple[int, float]]]]:
    """Expanding-origin, multi-horizon forecast backtest of every method.

    Each forecast uses only information available at its origin: beta is
    refitted on the years up to that origin, the trend window is what exists at
    that origin, and the path is anchored on that origin's published CEPCI.
    Returns the metric rows and the index's signed relative error per horizon.
    """
    collected: dict[str, dict[int, list[tuple[float, float]]]] = {
        method: {h: [] for h in range(1, max_horizon + 1)} for method in METHODS
    }
    errors: dict[int, list[tuple[int, float]]] = {
        h: [] for h in range(1, max_horizon + 1)
    }

    for origin in range(first_origin, last_origin + 1):
        horizon = min(max_horizon, LAST_ORIGIN - origin)
        if horizon < 1:
            continue
        paths = _method_paths(data, origin, horizon)
        for method in METHODS:
            for h in range(1, horizon + 1):
                target = origin + h
                collected[method][h].append((paths[method][target], CEPCI_PUBLISHED[target]))
        for h in range(1, horizon + 1):
            target = origin + h
            errors[h].append((origin, paths["index"][target] / CEPCI_PUBLISHED[target] - 1))

    rows: list[BacktestRow] = []
    for method in METHODS:
        for h in range(1, max_horizon + 1):
            stats = metrics(collected[method][h])
            if stats["n"] == 0:
                continue
            rows.append(
                BacktestRow(
                    method=method,
                    horizon=h,
                    n=stats["n"],
                    me=stats["me"],
                    mae=stats["mae"],
                    mape=stats["mape"],
                    rmse=stats["rmse"],
                    max_rel=stats["max_rel"],
                )
            )
    return rows, errors


def backtest_errors(
    data: AnnualData,
    first_origin: int = FIRST_ORIGIN,
    last_origin: int = LAST_ORIGIN,
    max_horizon: int = MAX_HORIZON,
) -> dict[int, list[tuple[int, float]]]:
    """Signed relative forecast error of the index, per horizon."""
    return rolling_backtest(data, first_origin, last_origin, max_horizon)[1]


def coverage(envelope: dict[int, float], errors: dict[int, list[tuple[int, float]]]) -> dict[int, float]:
    """Share of realised values inside a band of the given half-widths."""
    out = {}
    for h, pairs in errors.items():
        if not pairs or h not in envelope:
            continue
        out[h] = sum(abs(e) <= envelope[h] for _, e in pairs) / len(pairs)
    return out


def skill_scores(rows: list[BacktestRow]) -> dict[int, dict[str, float]]:
    """Fractional MAE reduction against the random walk, per horizon."""
    by = {(r.method, r.horizon): r.mae for r in rows}
    out: dict[int, dict[str, float]] = {}
    for h in sorted({r.horizon for r in rows}):
        base = by.get(("random_walk", h))
        if not base:
            continue
        out[h] = {
            method: 1.0 - by[(method, h)] / base
            for method in METHODS
            if (method, h) in by and method != "random_walk"
        }
    return out


def in_sample(data: AnnualData, years: list[int] | None = None,
              weights: dict[str, float] | None = None,
              beta: float = BETA,
              lag: int = 1) -> tuple[list[dict], dict[str, float]]:
    """Year by year fit over the calibration window, plus summary statistics."""
    years = CALIBRATION if years is None else years
    weights = WEIGHTS if weights is None else weights
    rows = []
    for year in years:
        modelled = _raw(data, year, weights, beta, lag)
        actual = CEPCI_PUBLISHED[year]
        cycle = beta * cycle_term(data, year, lag)
        basket_only = modelled / (1 + cycle)
        rows.append(
            {
                "year": year,
                "actual": actual,
                "modelled": modelled,
                "error": modelled - actual,
                "error_pct": modelled / actual - 1,
                "basket_only": basket_only,
                "cycle_pct": (modelled / basket_only - 1),
            }
        )
    pairs = [(r["modelled"], r["actual"]) for r in rows]
    summary = metrics(pairs)
    summary["r2"] = r_squared(pairs)
    return rows, summary


def weight_sensitivity(
    data: AnnualData,
    draws: int = WEIGHT_DRAWS,
    concentrations: tuple[float, ...] = WEIGHT_CONCENTRATIONS,
    seed: int = WEIGHT_SEED,
    years: list[int] | None = None,
) -> list[dict]:
    """Dirichlet perturbation of the weight vector, in-sample MAD per scale.

    A concentration of ``c`` gives Dirichlet(alpha = c * w): small c is a large
    perturbation. Each draw re-fits beta, because a different basket implies a
    different cycle residual.
    """
    years = CALIBRATION if years is None else years
    names = list(WEIGHTS)
    base = [WEIGHTS[name] for name in names]
    out = []
    for concentration in concentrations:
        rng = random.Random(seed)
        alphas = [concentration * w for w in base]
        mads = []
        for _ in range(draws):
            gammas = [rng.gammavariate(a, 1.0) for a in alphas]
            total = sum(gammas)
            weights = {name: value / total for name, value in zip(names, gammas)}
            beta = fit_beta(data, years, weights=weights)
            mads.append(
                sum(
                    abs(_raw(data, year, weights, beta, 1) / CEPCI_PUBLISHED[year] - 1)
                    for year in years
                )
                / len(years)
            )
        mads.sort()
        out.append(
            {
                "concentration": concentration,
                "draws": draws,
                "p05": mads[int(0.05 * draws)],
                "p25": mads[int(0.25 * draws)],
                "median": mads[draws // 2],
                "p75": mads[int(0.75 * draws)],
                "p95": mads[int(0.95 * draws)],
                "min": mads[0],
                "max": mads[-1],
            }
        )
    return out


def lag_sensitivity(data: AnnualData) -> list[dict]:
    """Re-fit beta and re-score for cycle lags 0, 2 and the production lag 1."""
    out = []
    for lag in CYCLE_LAGS:
        years = [y for y in CALIBRATION if y - lag >= BASE_YEAR]
        beta = fit_beta(data, years, lag=lag)
        _, summary = in_sample(data, years, beta=beta, lag=lag)
        out.append(
            {
                "lag": lag,
                "beta": beta,
                "mae": summary["mae"],
                "mape": summary["mape"],
                "rmse": summary["rmse"],
                "max_rel": summary["max_rel"],
                "r2": summary["r2"],
            }
        )
    return out


def window_sensitivity(data: AnnualData, horizon: int = 2035) -> list[dict]:
    """Forward growth and the 2035 point under different trend windows."""
    latest = max(data.values[CYCLE])
    complete = max(y for y in data.values[CYCLE] if not data.partial.get(y, False))
    out = []
    for window in TREND_WINDOWS:
        g = trend_growth(data, complete, window)
        path = forecast(
            data, latest, horizon - latest, growth=g, anchor=ANCHOR_YEAR
        )
        out.append(
            {
                "window": window,
                "growth": g,
                "value_2027": path[latest + 1],
                "value_2030": path[2030],
                "value_2035": path[horizon],
            }
        )
    return out


def sub_periods(data: AnnualData) -> list[dict]:
    """Fit quality before and after the 2021 supply shock."""
    out = []
    for label, years in (
        ("2013-2018", list(range(2013, 2019))),
        ("2019-2024", list(range(2019, 2025))),
    ):
        _, summary = in_sample(data, years)
        out.append(
            {
                "period": label,
                "n": summary["n"],
                "mae": summary["mae"],
                "mape": summary["mape"],
                "rmse": summary["rmse"],
                "me": summary["me"],
                "max_rel": summary["max_rel"],
            }
        )
    return out


def growth_comparison(data: AnnualData) -> dict[str, float]:
    """Agreement between index growth and published CEPCI growth, 2014-2024."""
    rows, _ = in_sample(data)
    years = [r["year"] for r in rows if r["year"] > BASE_YEAR]
    index_growth, cepci_growth = [], []
    for year in years:
        index_growth.append(
            _raw(data, year, WEIGHTS, BETA, 1) / _raw(data, year - 1, WEIGHTS, BETA, 1) - 1
        )
        cepci_growth.append(CEPCI_PUBLISHED[year] / CEPCI_PUBLISHED[year - 1] - 1)
    diffs = [i - c for i, c in zip(index_growth, cepci_growth)]
    return {
        "n": len(years),
        "pearson": correlation(index_growth, cepci_growth),
        "spearman": spearman(index_growth, cepci_growth),
        "tracking_error": math.sqrt(sum(d * d for d in diffs) / len(diffs)),
        "mean_gap": sum(diffs) / len(diffs),
    }


def beta_stability(data: AnnualData) -> list[dict]:
    """Beta re-fitted on expanding windows, to show it does not drift."""
    out = []
    for origin in range(FIRST_ORIGIN, LAST_ORIGIN + 1):
        years = [y for y in CALIBRATION if y <= origin]
        out.append({"origin": origin, "years": len(years), "beta": fit_beta(data, years)})
    return out


def forward_decomposition(data: AnnualData, horizon: int = 2035) -> list[dict]:
    """Split each projected year's growth into basket and cycle contributions.

    This is the answer to "is the yearly forward path right": the path is one
    basket rate compounded, plus a single level shift when the cycle term
    switches from the last measured oil year to the flat forward assumption.
    """
    latest = max(data.values[CYCLE])
    complete = max(y for y in data.values[CYCLE] if not data.partial.get(y, False))
    g = trend_growth(data, complete)
    path = forecast(data, latest, horizon - latest, growth=g, anchor=ANCHOR_YEAR)
    rows = []
    scale = CEPCI_PUBLISHED[ANCHOR_YEAR] / _raw(data, ANCHOR_YEAR, WEIGHTS, BETA, 1)
    previous = _raw(data, latest, WEIGHTS, BETA, 1) * scale
    for year in range(latest + 1, horizon + 1):
        value = path[year]
        rows.append(
            {
                "year": year,
                "value": value,
                "growth": value / previous - 1,
                "basket_growth": g,
                "cycle_step": (value / previous) / (1 + g) - 1,
            }
        )
        previous = value
    return rows


def summary(data: AnnualData) -> dict:
    """One call that returns every study, for the paper generator."""
    rows, errors = rolling_backtest(data)
    in_sample_rows, insample = in_sample(data)
    envelope = error_envelope(data)
    return {
        "in_sample": insample,
        "in_sample_rows": in_sample_rows,
        "backtest": rows,
        "errors": errors,
        "envelope": envelope,
        "loo": envelope_loo(data),
        "legacy_coverage": legacy_band_coverage(data),
        "contemporaneous": contemporaneous_backtest(data),
        "skill": skill_scores(rows),
        "beta_stability": beta_stability(data),
        "weights": weight_sensitivity(data),
        "lags": lag_sensitivity(data),
        "windows": window_sensitivity(data),
        "sub_periods": sub_periods(data),
        "growth": growth_comparison(data),
        "decomposition": forward_decomposition(data),
    }
