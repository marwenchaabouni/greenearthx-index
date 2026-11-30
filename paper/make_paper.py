"""Build the technical paper and every supporting table from the model itself.

Nothing in the paper is written by hand: the prose lives in
``paper_template.md`` with placeholders, and this script fills them from a
single run of the validation suite. A number that cannot be resolved raises,
so a stale or mistyped placeholder fails loudly instead of publishing.

    python paper/make_paper.py

Writes:
    paper/GreenEarthX Index - Technical Paper.md
    paper/tables/<name>.md
    paper/tables/<name>.csv
    paper/metrics.json
"""

from __future__ import annotations

import csv
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from greenearthx_index import validation as v  # noqa: E402
from greenearthx_index.constants import (  # noqa: E402
    ANCHOR_VALUE,
    ANCHOR_YEAR,
    BETA,
    CEPCI_PUBLISHED,
    CEPCI_SUB_INDICES,
    FACTORS,
    HORIZON,
    LOCATION_FACTOR_BASIS,
    LOCATION_FACTOR_SOURCE,
    LOCATION_FACTORS,
    SUB_INDEX_WEIGHTS,
    WEIGHTS,
)
from greenearthx_index.model import build  # noqa: E402
from greenearthx_index.sources import read_pinned  # noqa: E402

PAPER_DIR = ROOT / "paper"
TABLE_DIR = PAPER_DIR / "tables"
DATA = ROOT / "data"

METHOD_LABEL = {
    "index": "GreenEarthX index",
    "index_no_cycle": "index, no cycle term",
    "random_walk": "random walk",
    "drift": "historical drift",
    "log_trend": "log-linear trend",
}


# --------------------------------------------------------------------------
# formatting


def markdown(headers: list[str], rows: list[list[str]], align: list[str] | None = None) -> str:
    align = align or ["---"] * len(headers)
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(align) + " |",
    ]
    lines += ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join(lines)


def write_csv(name: str, headers: list[str], rows: list[list[str]]) -> None:
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    with open(TABLE_DIR / f"{name}.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(headers)
        writer.writerows(rows)


def table(name: str, headers: list[str], rows: list[list[str]], align: list[str] | None = None) -> str:
    write_csv(name, headers, rows)
    body = markdown(headers, rows, align)
    (TABLE_DIR / f"{name}.md").write_text(body + "\n", encoding="utf-8")
    return body


def pct(value: float, digits: int = 2, sign: bool = False) -> str:
    if value != value:  # NaN
        return "n/a"
    if round(value * 100, digits) == 0:
        sign = False
    text = f"{value * 100:+.{digits}f}%" if sign else f"{value * 100:.{digits}f}%"
    return text


def num(value: float, digits: int = 1) -> str:
    return f"{value:,.{digits}f}".replace(",", " ")


def count_tests() -> str:
    """Run the suite and return its size, so the paper never claims a stale count."""
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise SystemExit("test suite failed; refusing to build the paper\n" + proc.stderr[-3000:])
    match = re.search(r"Ran (\d+) tests", proc.stderr)
    if not match:
        raise SystemExit("could not read the test count from the suite output")
    return match.group(1)


# --------------------------------------------------------------------------


def main() -> int:
    data = read_pinned(DATA / "annual_series.csv")
    res = v.summary(data)
    envelope = v.error_envelope(data)
    normal = v.error_envelope(data, exclude_origins=(2020,))
    result = build(data, band=envelope)

    rows_by_method = {(r.method, r.horizon): r for r in res["backtest"]}
    horizons = sorted({r.horizon for r in res["backtest"]})

    tables: dict[str, str] = {}

    # --- T1 specification ---------------------------------------------------
    spec_rows = []
    for name, spec in SUB_INDEX_WEIGHTS.items():
        spec_rows.append(
            [
                name,
                spec["series_id"],
                f"{spec['weight']:.4f}",
                ", ".join(spec["categories"]),
            ]
        )
    tables["specification"] = table(
        "specification",
        ["Factor", "Public series", "Weight", "CEPCI 2002 categories covered"],
        spec_rows,
    )

    # --- T2 in-sample by year ----------------------------------------------
    rows = [
        [
            str(r["year"]),
            num(r["actual"]),
            num(r["modelled"]),
            pct(r["error_pct"], sign=True),
            pct(r["cycle_pct"], sign=True),
        ]
        for r in res["in_sample_rows"]
    ]
    tables["in_sample"] = table(
        "in_sample",
        ["Year", "Published CEPCI", "Model", "Error", "Cycle contribution"],
        rows,
        ["---", "---:", "---:", "---:", "---:"],
    )

    ins = res["in_sample"]
    tables["in_sample_summary"] = table(
        "in_sample_summary",
        ["Statistic", "Value"],
        [
            ["Observations", str(ins["n"])],
            ["Mean absolute error", f"{num(ins['mae'])} index points"],
            ["Mean absolute percentage error", pct(ins["mape"])],
            ["Root mean squared error", f"{num(ins['rmse'])} index points"],
            ["Mean error (bias)", f"{ins['me']:+.2f} index points"],
            ["Largest absolute error", f"{num(ins['max_abs'])} points ({pct(ins['max_rel'])})"],
            ["Coefficient of determination", f"{ins['r2']:.4f}"],
        ],
    )

    # --- T3 contemporaneous backtest ---------------------------------------
    ct_rows, ct = res["contemporaneous"]
    rows = [
        [
            str(r["year"]),
            num(r["actual"]),
            num(r["modelled"]),
            pct(r["error_pct"], sign=True),
            pct(r["naive_pct"], sign=True),
        ]
        for r in ct_rows
    ]
    tables["contemporaneous"] = table(
        "contemporaneous",
        ["Year", "Published CEPCI", "Rolling-beta model", "Model error", "Naive one-year change"],
        rows,
        ["---", "---:", "---:", "---:", "---:"],
    )

    tables["contemporaneous_summary"] = table(
        "contemporaneous_summary",
        ["Statistic", "Rolling-beta model", "Random walk"],
        [
            ["Mean absolute percentage error", pct(ct["model"]["mape"]), pct(ct["naive"]["mape"])],
            ["Mean absolute error", f"{num(ct['model']['mae'])} pts", f"{num(ct['naive']['mae'])} pts"],
            ["Root mean squared error", f"{num(ct['model']['rmse'])} pts", f"{num(ct['naive']['rmse'])} pts"],
            ["Largest error", pct(ct["model"]["max_rel"]), pct(ct["naive"]["max_rel"])],
        ],
        ["---", "---:", "---:"],
    )

    # --- T4 forecast backtest by horizon -----------------------------------
    rows = []
    for h in horizons:
        row = [str(h)]
        for method in v.METHODS:
            metric = rows_by_method.get((method, h))
            row.append(pct(metric.mape) if metric else "")
        row.append(str(round(rows_by_method[("index", h)].n)))
        rows.append(row)
    tables["backtest_mape"] = table(
        "backtest_mape",
        ["Horizon (years)"] + [METHOD_LABEL[m] for m in v.METHODS] + ["n"],
        rows,
        ["---"] + ["---:"] * (len(v.METHODS) + 1),
    )

    rows = []
    for h in horizons:
        row = [str(h)]
        for method in v.METHODS:
            metric = rows_by_method.get((method, h))
            row.append(num(metric.mae) if metric else "")
        rows.append(row)
    tables["backtest_mae"] = table(
        "backtest_mae",
        ["Horizon (years)"] + [METHOD_LABEL[m] for m in v.METHODS],
        rows,
        ["---"] + ["---:"] * len(v.METHODS),
    )

    # --- T5 skill -----------------------------------------------------------
    rows = []
    for h in horizons:
        sk = res["skill"].get(h, {})
        rows.append(
            [str(h)]
            + [pct(sk[m], 1, sign=True) if m in sk else "" for m in v.METHODS if m != "random_walk"]
        )
    tables["skill"] = table(
        "skill",
        ["Horizon (years)"] + [METHOD_LABEL[m] for m in v.METHODS if m != "random_walk"],
        rows,
        ["---"] + ["---:"] * (len(v.METHODS) - 1),
    )

    # --- T6 band calibration ------------------------------------------------
    rows = []
    for h in sorted(res["legacy_coverage"]):
        observed = max((abs(e) for _, e in res["errors"][h]), default=float("nan"))
        rows.append(
            [
                str(h),
                str(len(res["errors"][h])),
                pct(observed),
                pct(envelope[h]),
                pct(normal[h]),
                pct(res["legacy_coverage"][h], 0),
                pct(res["loo"].get(h, float("nan")), 0),
            ]
        )
    tables["band"] = table(
        "band",
        [
            "Horizon (years)",
            "Forecasts",
            "Largest observed error",
            "Published half-width",
            "Normal-times half-width",
            "Legacy band coverage",
            "Leave-one-out coverage",
        ],
        rows,
        ["---"] + ["---:"] * 6,
    )

    # --- T7 weight sensitivity ---------------------------------------------
    rows = [
        [
            f"{w['concentration']:.0f}",
            pct(w["p05"]),
            pct(w["median"]),
            pct(w["p95"]),
            pct(w["max"]),
        ]
        for w in res["weights"]
    ]
    tables["weights"] = table(
        "weights",
        ["Dirichlet concentration", "p05", "Median", "p95", "Maximum"],
        rows,
        ["---"] + ["---:"] * 4,
    )

    # --- T8 lag -------------------------------------------------------------
    rows = [
        [str(l["lag"]), f"{l['beta']:.4f}", pct(l["mape"]), num(l["rmse"]), pct(l["max_rel"]), f"{l['r2']:.4f}"]
        for l in res["lags"]
    ]
    tables["lag"] = table(
        "lag",
        ["Cycle lag (years)", "Fitted beta", "MAPE", "RMSE", "Largest error", "R-squared"],
        rows,
        ["---"] + ["---:"] * 5,
    )

    # --- T9 window ----------------------------------------------------------
    rows = [
        [
            str(w["window"]),
            pct(w["growth"]),
            num(w["value_2027"]),
            num(w["value_2030"]),
            num(w["value_2035"]),
        ]
        for w in res["windows"]
    ]
    tables["window"] = table(
        "window",
        ["Trend window (years)", "Basket growth", "2027", "2030", "2035"],
        rows,
        ["---"] + ["---:"] * 4,
    )

    # --- T10 sub-periods ----------------------------------------------------
    rows = [
        [s["period"], str(s["n"]), pct(s["mape"]), num(s["rmse"]), pct(s["max_rel"])]
        for s in res["sub_periods"]
    ]
    tables["sub_periods"] = table(
        "sub_periods",
        ["Window", "Observations", "MAPE", "RMSE", "Largest error"],
        rows,
        ["---", "---:"] + ["---:"] * 3,
    )

    # --- T11 beta stability -------------------------------------------------
    rows = [
        [str(b["origin"]), str(b["years"]), f"{b['beta']:.4f}"]
        for b in res["beta_stability"]
    ]
    tables["beta"] = table(
        "beta",
        ["Calibration ends", "Years used", "Fitted beta"],
        rows,
        ["---", "---:", "---:"],
    )

    # --- T12 growth agreement ----------------------------------------------
    growth = res["growth"]
    tables["growth"] = table(
        "growth",
        ["Statistic", "Value"],
        [
            ["Years compared", str(growth["n"])],
            ["Pearson correlation of annual growth", f"{growth['pearson']:.3f}"],
            ["Spearman rank correlation", f"{growth['spearman']:.3f}"],
            ["Tracking error", pct(growth["tracking_error"])],
            ["Mean growth gap", pct(growth["mean_gap"], 3, sign=True)],
        ],
    )

    # --- T13 forward decomposition -----------------------------------------
    rows = [
        [
            str(d["year"]),
            num(d["value"]),
            pct(d["growth"], sign=True),
            pct(d["basket_growth"], sign=True),
            pct(d["cycle_step"], sign=True),
        ]
        for d in res["decomposition"]
    ]
    tables["forward"] = table(
        "forward",
        ["Year", "Central value", "Year-on-year growth", "Basket component", "Cycle component"],
        rows,
        ["---", "---:"] + ["---:"] * 3,
    )

    # --- T14 appendix: the series ------------------------------------------
    rows = [
        [
            str(r["year"]),
            num(r["index"]),
            num(r["low"]),
            num(r["high"]),
            r["status"],
            r["cepci_published"],
            r.get("cepci_reference", ""),
        ]
        for r in result.rows
        if r["year"] >= 2013
    ]
    tables["series"] = table(
        "series",
        ["Year", "Index", "Low", "High", "Status", "Published CEPCI", "Derived 2025 reference"],
        rows,
        ["---"] + ["---:"] * 3 + ["---", "---:", "---:"],
    )

    # --- T15 appendix: sub-indices -----------------------------------------
    tables["sub_indices"] = table(
        "sub_indices",
        ["CEPCI 2002 sub-index", "Weight"],
        [[name, f"{weight:.3f}"] for name, weight in CEPCI_SUB_INDICES.items()],
        ["---", "---:"],
    )

    # --- T16 location factors ----------------------------------------------
    tables["location_factors"] = table(
        "location_factors",
        ["Region", "Location", "Factor"],
        [[row["region"], row["location"], f"{row['factor']:.2f}"] for row in LOCATION_FACTORS],
        ["---", "---", "---:"],
    )

    # ---------------------------------------------------------------------
    # values used inline in the prose

    i_first = rows_by_method[("index", 1)]
    rw_first = rows_by_method[("random_walk", 1)]
    i_second = rows_by_method[("index", 2)]
    i_third = rows_by_method[("index", 3)]
    i_fourth = rows_by_method[("index", 4)]
    i_sixth = rows_by_method[("index", 6)]
    rw_sixth = rows_by_method[("random_walk", 6)]

    measured_2025 = result.row(2025)["index"]
    second_largest = sorted((abs(r["error_pct"]) for r in res["in_sample_rows"]), reverse=True)[1]
    values = {
        "beta": f"{BETA:.4f}",
        "anchor_year": str(ANCHOR_YEAR),
        "anchor_value": f"{ANCHOR_VALUE:.1f}",
        "horizon": str(HORIZON),
        "ins_mape": pct(ins["mape"]),
        "ins_mae": num(ins["mae"]),
        "ins_rmse": num(ins["rmse"]),
        "ins_max": pct(ins["max_rel"]),
        "ins_second": pct(second_largest),
        "ins_r2": f"{ins['r2']:.3f}",
        "ins_bias": f"{ins['me']:+.2f}",
        "ct_model_mape": pct(ct["model"]["mape"]),
        "ct_naive_mape": pct(ct["naive"]["mape"]),
        "ct_model_max": pct(ct["model"]["max_rel"]),
        "bt_n1": str(i_first.n),
        "bt_n6": str(i_sixth.n),
        "bt_i1": pct(i_first.mape),
        "bt_rw1": pct(rw_first.mape),
        "bt_i2": pct(i_second.mape),
        "bt_i3": pct(i_third.mape),
        "bt_i4": pct(i_fourth.mape),
        "bt_i6": pct(i_sixth.mape),
        "bt_rw6": pct(rw_sixth.mape),
        "skill1": pct(res["skill"][1]["index"], 1, sign=True),
        "skill3": pct(res["skill"][3]["index"], 1, sign=True),
        "skill6": pct(res["skill"][6]["index"], 1, sign=True),
        "env1": pct(envelope[1]),
        "env2": pct(envelope[2]),
        "env9": pct(envelope[9]),
        "normal1": pct(normal[1]),
        "legacy1": pct(res["legacy_coverage"][1], 0),
        "legacy4": pct(res["legacy_coverage"][4], 0),
        "loo1": pct(res["loo"][1], 0),
        "w10_p05": pct(res["weights"][0]["p05"]),
        "w10_p95": pct(res["weights"][0]["p95"]),
        "median": pct(res["weights"][0]["median"]),
        "lag1_mape": pct(next(l for l in res["lags"] if l["lag"] == 1)["mape"]),
        "lag0_mape": pct(next(l for l in res["lags"] if l["lag"] == 0)["mape"]),
        "lag2_mape": pct(next(l for l in res["lags"] if l["lag"] == 2)["mape"]),
        "w5": pct(res["windows"][0]["growth"]),
        "w10": pct(res["windows"][2]["growth"]),
        "w12": pct(res["windows"][3]["growth"]),
        "w5_2035": num(res["windows"][0]["value_2035"]),
        "w10_2035": num(res["windows"][2]["value_2035"]),
        "w12_2035": num(res["windows"][3]["value_2035"]),
        "sp_first": pct(res["sub_periods"][0]["mape"]),
        "sp_second": pct(res["sub_periods"][1]["mape"]),
        "pearson": f"{growth['pearson']:.3f}",
        "spearman": f"{growth['spearman']:.3f}",
        "tracking": pct(growth["tracking_error"]),
        "beta_min": f"{min(b['beta'] for b in res['beta_stability']):.4f}",
        "beta_max": f"{max(b['beta'] for b in res['beta_stability']):.4f}",
        "g_forward": pct(res["decomposition"][0]["basket_growth"]),
        "step_2027": pct(res["decomposition"][0]["growth"], sign=True),
        "cycle_2027": pct(res["decomposition"][0]["cycle_step"], sign=True),
        "v2027": num(result.row(2027)["index"]),
        "v2035": num(result.row(2035)["index"]),
        "low2035": num(result.row(2035)["low"]),
        "high2035": num(result.row(2035)["high"]),
        "v2025": num(measured_2025),
        "v2026": num(result.row(2026)["index"]),
        "ref2025": num(812.8),
        "gap2025": pct(measured_2025 / 812.8 - 1, 1, sign=True),
        "mad": pct(result.mad),
        "worst": pct(result.max_dev, 1, sign=True),
        "worst_year": str(result.max_dev_year),
        "basket_trend": pct(result.basket_growth),
        "latest": str(result.latest),
        "complete": str(result.last_complete),
        "brent": f"{result.brent_latest:.1f}",
        "location_basis": LOCATION_FACTOR_BASIS,
        "location_source": LOCATION_FACTOR_SOURCE,
        "n_tests": count_tests(),
    }

    metrics = {
        "in_sample": ins,
        "contemporaneous": ct,
        "backtest": [r.__dict__ for r in res["backtest"]],
        "skill": res["skill"],
        "envelope": envelope,
        "normal_envelope": normal,
        "legacy_coverage": res["legacy_coverage"],
        "loo": res["loo"],
        "weights": res["weights"],
        "lags": res["lags"],
        "windows": res["windows"],
        "sub_periods": res["sub_periods"],
        "beta_stability": res["beta_stability"],
        "growth": growth,
        "decomposition": res["decomposition"],
        "values": values,
    }
    (PAPER_DIR / "metrics.json").write_text(
        json.dumps(metrics, indent=2, default=str), encoding="utf-8"
    )

    template = (PAPER_DIR / "paper_template.md").read_text(encoding="utf-8")

    def substitute(text: str) -> str:
        def table_sub(match: re.Match) -> str:
            name = match.group(1)
            if name not in tables:
                raise KeyError(f"unknown table placeholder: {name}")
            return tables[name]

        text = re.sub(r"\{\{t:([a-z0-9_]+)\}\}", table_sub, text)

        def value_sub(match: re.Match) -> str:
            key = match.group(1)
            if key not in values:
                raise KeyError(f"unknown value placeholder: {key}")
            return values[key]

        return re.sub(r"\{\{v:([a-z0-9_]+)\}\}", value_sub, text)

    rendered = substitute(template)
    out = PAPER_DIR / "GreenEarthX Index - Technical Paper.md"
    out.write_text(rendered, encoding="utf-8")
    print(f"wrote {out}")
    print(f"tables: {len(tables)} in {TABLE_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
