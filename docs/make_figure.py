"""Render every figure in docs/ from the model itself.

Standard library only, so the repository stays installable anywhere and the
figures are regenerated with the data. Nothing here is hand-drawn: each figure
is a function of the pinned data and the same validation code the paper uses.

    python docs/make_figure.py

Writes:
    docs/index-vs-cepci.svg   the series, the band, and the join
    docs/fit.svg              model against published CEPCI, 2013-2024
    docs/skill.svg            forecast error against a random walk, by horizon
    docs/envelope.svg         observed forecast error against the published band
"""

from __future__ import annotations

import csv
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from greenearthx_index import validation as v  # noqa: E402
from greenearthx_index.constants import CEPCI_PUBLISHED  # noqa: E402
from greenearthx_index.model import build  # noqa: E402
from greenearthx_index.sources import read_pinned  # noqa: E402

DATA = ROOT / "data"
OUT = ROOT / "docs"

NAVY = "#1b2a41"
GREEN = "#2f7d5d"
RED = "#b3453a"
AMBER = "#c08a2e"
BAND = "#cfe3d8"
GREY = "#8a8f98"
LIGHT = "#e6e8eb"
INK = "#222222"

SERIF = "Georgia, 'Times New Roman', serif"


# --------------------------------------------------------------------------
# svg primitives


def esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def t(x: float, y: float, s: str, size: float = 13, fill: str = INK,
      anchor: str = "start", weight: str = "normal", family: str = SERIF) -> str:
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" font-weight="{weight}" '
            f'font-family="{family}">{esc(s)}</text>')


def seg(x1, y1, x2, y2, stroke=GREY, w=1.0, dash=None) -> str:
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{stroke}" stroke-width="{w}"{d}/>')


def poly(points, stroke=NAVY, w=2.4, dash=None, fill="none", opacity=1.0) -> str:
    d = " ".join(f"{'M' if i == 0 else 'L'}{px:.1f},{py:.1f}" for i, (px, py) in enumerate(points))
    da = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{w}" '
            f'opacity="{opacity}"{da}/>')


def rect(x, y, w, h, fill=BAND, opacity=1.0, stroke=None, dash=None) -> str:
    s = f' stroke="{stroke}"' if stroke else ""
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
            f'fill="{fill}" opacity="{opacity}"{s}{d}/>')


def dot(x, y, r=3.4, fill=NAVY) -> str:
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}"/>'


def legend(x, y, items) -> list[str]:
    out = []
    for i, (label, colour, kind) in enumerate(items):
        yy = y + i * 26
        if kind == "bar":
            out.append(rect(x, yy - 6, 18, 12, fill=colour))
        elif kind == "dash":
            out.append(seg(x, yy, x + 22, yy, stroke=colour, w=2.4, dash="7 5"))
        elif kind == "step":
            out.append(seg(x, yy, x + 22, yy, stroke=colour, w=2.6))
        else:
            out.append(seg(x, yy, x + 22, yy, stroke=colour, w=2.4))
        out.append(t(x + 30, yy + 4, label, size=12, fill="#333"))
    return out


def svg(width: int, height: int, parts: list[str]) -> str:
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" font-family="{SERIF}">')
    return "\n".join([head, f'<rect width="{width}" height="{height}" fill="#ffffff"/>'] + parts + ["</svg>"])


def ybands(parts, left, plot_w, top, plot_h, y_min, y_max, step, suffix="") -> None:
    value = y_min
    while value <= y_max:
        yy = top + plot_h - (value - y_min) / (y_max - y_min) * plot_h
        parts.append(seg(left, yy, left + plot_w, yy, stroke=LIGHT, w=1))
        parts.append(t(left - 12, yy + 4, f"{value:g}{suffix}", size=12, fill=GREY, anchor="end"))
        value += step


# --------------------------------------------------------------------------
# figure 1: the series and the band


def figure_index() -> str:
    W, H = 960, 500
    LEFT, RIGHT, TOP, BOTTOM = 76, 220, 52, 62
    PLOT_W = W - LEFT - RIGHT
    PLOT_H = H - TOP - BOTTOM
    YEAR_MIN, YEAR_MAX = 1990, 2035
    Y_MIN, Y_MAX = 300, 1800

    def sx(year): return LEFT + (year - YEAR_MIN) / (YEAR_MAX - YEAR_MIN) * PLOT_W
    def sy(value): return TOP + PLOT_H - (value - Y_MIN) / (Y_MAX - Y_MIN) * PLOT_H

    with open(DATA / "greenearthx_index.csv", newline="", encoding="utf-8") as handle:
        rows = [{**r, "year": int(r["year"]), "index": float(r["index"]),
                 "low": float(r["low"]), "high": float(r["high"])}
                for r in csv.DictReader(handle)]

    published = [(r["year"], r["index"]) for r in rows if r["status"] == "published"]
    measured = [(r["year"], r["index"]) for r in rows if r["status"] in {"measured", "published"}][-4:]
    projected = [(r["year"], r["index"]) for r in rows if r["status"] == "projected"]
    band = [(r["year"], r["low"]) for r in rows if r["status"] == "projected"]
    band += [(r["year"], r["high"]) for r in reversed(rows) if r["status"] == "projected"]
    join = published[-1]

    parts = []
    ybands(parts, LEFT, PLOT_W, TOP, PLOT_H, 400, 1800, 200)
    for year in range(1990, 2036, 5):
        parts.append(seg(sx(year), TOP + PLOT_H, sx(year), TOP + PLOT_H + 6, stroke=GREY))
        parts.append(t(sx(year), TOP + PLOT_H + 26, str(year), size=12, fill=GREY, anchor="middle"))
    parts.append(seg(LEFT, TOP + PLOT_H, LEFT + PLOT_W, TOP + PLOT_H, stroke=GREY, w=1.2))
    parts.append(poly([(sx(y), sy(v)) for y, v in band], fill=BAND, opacity=0.85, stroke="none"))
    parts.append(poly([(sx(y), sy(v)) for y, v in published], stroke=NAVY))
    parts.append(poly([(sx(y), sy(v)) for y, v in measured], stroke=GREEN))
    parts.append(poly([(sx(y), sy(v)) for y, v in projected], stroke=GREEN, w=2, dash="7 5"))
    parts.append(seg(sx(join[0]), TOP, sx(join[0]), TOP + PLOT_H, stroke=GREY, dash="3 4"))
    parts.append(t(sx(join[0]) + 8, TOP + 16, "CEPCI stops", size=12, fill=GREY))
    parts += legend(LEFT + PLOT_W + 26, TOP + 12, [
        ("Published CEPCI", NAVY, "line"),
        ("GreenEarthX measured", GREEN, "line"),
        ("GreenEarthX projected", GREEN, "dash"),
        ("Low to high band", BAND, "bar"),
    ])
    parts.append(t(LEFT, TOP - 20, "Plant cost index on the CEPCI scale, 1990 to 2035", size=16, fill=NAVY, weight="bold"))
    return svg(W, H, parts)


# --------------------------------------------------------------------------
# figure 2: fit against published CEPCI


def figure_fit(result) -> str:
    W, H = 960, 640
    LEFT, RIGHT = 84, 230
    PLOT_W = W - LEFT - RIGHT
    TOP, TOP_H = 62, 300
    BOT, BOT_H = 430, 150

    years = list(range(2013, 2025))
    model = {y: result.row(y)["index"] for y in years}
    actual = {y: CEPCI_PUBLISHED[y] for y in years}
    err = {y: model[y] / actual[y] - 1 for y in years}

    Y_MIN, Y_MAX = 520, 840
    def sx(y): return LEFT + (y - years[0]) / (years[-1] - years[0]) * PLOT_W
    def sy(v): return TOP + TOP_H - (v - Y_MIN) / (Y_MAX - Y_MIN) * TOP_H
    E_MIN, E_MAX = -0.08, 0.08
    def ey(v): return BOT + BOT_H - (v - E_MIN) / (E_MAX - E_MIN) * BOT_H

    parts = []
    # top panel
    ybands(parts, LEFT, PLOT_W, TOP, TOP_H, 550, 800, 50)
    parts.append(seg(LEFT, TOP + TOP_H, LEFT + PLOT_W, TOP + TOP_H, stroke=GREY, w=1.2))
    parts.append(poly([(sx(y), sy(actual[y])) for y in years], stroke=NAVY))
    parts.append(poly([(sx(y), sy(model[y])) for y in years], stroke=GREEN, w=2.2, dash="6 4"))
    for y in years:
        parts.append(dot(sx(y), sy(actual[y]), fill=NAVY))
        parts.append(dot(sx(y), sy(model[y]), r=2.6, fill=GREEN))
    parts.append(t(LEFT, TOP - 22, "Model against published CEPCI, 2013 to 2024", size=16, fill=NAVY, weight="bold"))
    parts += legend(LEFT + PLOT_W + 20, TOP + 6, [
        ("Published CEPCI", NAVY, "line"),
        ("GreenEarthX model", GREEN, "dash"),
    ])
    # bottom panel: residuals
    ybands(parts, LEFT, PLOT_W, BOT, BOT_H, -6, 6, 6, suffix="%")
    parts.append(seg(LEFT, ey(0), LEFT + PLOT_W, ey(0), stroke=GREY, w=1.2))
    bar_w = PLOT_W / len(years) * 0.5
    for y in years:
        val = err[y]
        top_y = min(ey(0), ey(val))
        colour = RED if val > 0 else GREEN
        parts.append(rect(sx(y) - bar_w / 2, top_y, bar_w, abs(ey(val) - ey(0)), fill=colour, opacity=0.85))
    for y in years:
        parts.append(t(sx(y), BOT + BOT_H + 24, str(y)[2:], size=12, fill=GREY, anchor="middle"))
    parts.append(t(LEFT, BOT - 12, "Difference from published CEPCI (over-predicts above zero)", size=13, fill="#333"))
    return svg(W, H, parts)


# --------------------------------------------------------------------------
# figure 3: forecast skill


def figure_skill(rows) -> str:
    W, H = 960, 520
    LEFT, RIGHT, TOP, BOTTOM = 84, 230, 70, 70
    PLOT_W = W - LEFT - RIGHT
    PLOT_H = H - TOP - BOTTOM
    Y_MAX = 25.0

    by = {(r.method, r.horizon): r for r in rows}
    horizons = sorted({r.horizon for r in rows})
    index_m = [by[("index", h)].mape * 100 for h in horizons]
    rw_m = [by[("random_walk", h)].mape * 100 for h in horizons]
    skill = [1 - i / r for i, r in zip(index_m, rw_m)]

    def sy(v): return TOP + PLOT_H - v / Y_MAX * PLOT_H
    step = PLOT_W / len(horizons)
    bw = step * 0.3

    parts = []
    ybands(parts, LEFT, PLOT_W, TOP, PLOT_H, 0, 25, 5, suffix="%")
    parts.append(seg(LEFT, TOP + PLOT_H, LEFT + PLOT_W, TOP + PLOT_H, stroke=GREY, w=1.2))
    for i, h in enumerate(horizons):
        cx = LEFT + step * (i + 0.5)
        parts.append(rect(cx - bw - 2, sy(index_m[i]), bw, sy(0) - sy(index_m[i]), fill=GREEN, opacity=0.92))
        parts.append(rect(cx + 2, sy(rw_m[i]), bw, sy(0) - sy(rw_m[i]), fill=GREY, opacity=0.75))
        parts.append(t(cx, TOP + PLOT_H + 26, f"{h}y", size=12, fill=GREY, anchor="middle"))
        label = f"{skill[i]*100:+.0f}%"
        colour = GREEN if skill[i] >= 0 else RED
        parts.append(t(cx, TOP + 18, label, size=12, fill=colour, anchor="middle", weight="bold"))
    parts.append(t(LEFT, TOP - 24, "Forecast error by horizon: the index against a random walk", size=16, fill=NAVY, weight="bold"))
    parts.append(t(LEFT, TOP - 6, "Green is the index, grey is a random walk; the label is the index's skill.", size=12, fill=GREY))
    parts += legend(LEFT + PLOT_W + 22, TOP + 6, [
        ("GreenEarthX index", GREEN, "bar"),
        ("Random walk", GREY, "bar"),
    ])
    return svg(W, H, parts)


# --------------------------------------------------------------------------
# figure 4: the band versus the observed errors


def figure_envelope(rows, envelope) -> str:
    W, H = 960, 520
    LEFT, RIGHT, TOP, BOTTOM = 84, 240, 74, 70
    PLOT_W = W - LEFT - RIGHT
    PLOT_H = H - TOP - BOTTOM
    Y_MAX = 30.0

    by = {(r.method, r.horizon): r for r in rows}
    horizons = sorted({r.horizon for r in rows})
    observed = [by[("index", h)].max_rel * 100 for h in horizons]
    band = [envelope[h] * 100 for h in horizons]

    def sy(v): return TOP + PLOT_H - v / Y_MAX * PLOT_H
    step = PLOT_W / len(horizons)
    bw = step * 0.46

    parts = []
    ybands(parts, LEFT, PLOT_W, TOP, PLOT_H, 0, 30, 5, suffix="%")
    parts.append(seg(LEFT, TOP + PLOT_H, LEFT + PLOT_W, TOP + PLOT_H, stroke=GREY, w=1.2))
    for i, h in enumerate(horizons):
        cx = LEFT + step * (i + 0.5)
        parts.append(rect(cx - bw / 2, sy(observed[i]), bw, sy(0) - sy(observed[i]), fill=AMBER, opacity=0.9))
        parts.append(t(cx, TOP + PLOT_H + 26, f"{h}y", size=12, fill=GREY, anchor="middle"))
        parts.append(t(cx, sy(observed[i]) - 8, f"{observed[i]:.0f}", size=11, fill=AMBER, anchor="middle"))
    # step line of the published half-width
    pts = []
    for i, h in enumerate(horizons):
        cx = LEFT + step * (i + 0.5)
        pts.append((cx - step / 2, sy(band[i])))
        pts.append((cx + step / 2, sy(band[i])))
    parts.append(poly(pts, stroke=NAVY, w=2.6))
    parts.append(t(LEFT + PLOT_W - 6, sy(band[-1]) - 10, "published band", size=12, fill=NAVY, anchor="end", weight="bold"))
    parts.append(t(LEFT, TOP - 24, "Band half-width against the worst error the rule made", size=16, fill=NAVY, weight="bold"))
    parts.append(t(LEFT, TOP - 6, "Amber bars are observed errors; the line is the band that has to cover them.", size=12, fill=GREY))
    parts += legend(LEFT + PLOT_W + 22, TOP + 6, [
        ("Worst observed error", AMBER, "bar"),
        ("Published half-width", NAVY, "step"),
    ])
    return svg(W, H, parts)


# --------------------------------------------------------------------------


def main() -> None:
    data = read_pinned(DATA / "annual_series.csv")
    envelope = v.error_envelope(data)
    result = build(data, band=envelope)
    rows, _ = v.rolling_backtest(data)

    figures = {
        "index-vs-cepci.svg": figure_index(),
        "fit.svg": figure_fit(result),
        "skill.svg": figure_skill(rows),
        "envelope.svg": figure_envelope(rows, envelope),
    }
    for name, content in figures.items():
        (OUT / name).write_text(content, encoding="utf-8")
        print(f"wrote {OUT / name}")


if __name__ == "__main__":
    main()
