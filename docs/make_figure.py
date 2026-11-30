"""Render docs/index-vs-cepci.svg from data/greenearthx_index.csv.

Pure standard library: no plotting dependency, so the repository stays
installable anywhere and the figure is regenerated with the data.

    python docs/make_figure.py
"""

from __future__ import annotations

import csv
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "greenearthx_index.csv"
OUT = ROOT / "docs" / "index-vs-cepci.svg"

W, H = 960, 500
LEFT, RIGHT, TOP, BOTTOM = 76, 210, 42, 62
PLOT_W = W - LEFT - RIGHT
PLOT_H = H - TOP - BOTTOM

YEAR_MIN, YEAR_MAX = 1990, 2035
Y_MIN, Y_MAX = 300, 1800

NAVY = "#1b2a41"
GREEN = "#2f7d5d"
BAND = "#cfe3d8"
GREY = "#8a8f98"


def sx(year: int) -> float:
    return LEFT + (year - YEAR_MIN) / (YEAR_MAX - YEAR_MIN) * PLOT_W


def sy(value: float) -> float:
    return TOP + PLOT_H - (value - Y_MIN) / (Y_MAX - Y_MIN) * PLOT_H


def path(points: list[tuple[int, float]]) -> str:
    return " ".join(f"{'M' if i == 0 else 'L'}{sx(y):.1f},{sy(v):.1f}" for i, (y, v) in enumerate(points))


def main() -> None:
    with open(DATA, newline="", encoding="utf-8") as handle:
        rows = [
            {**row, "year": int(row["year"]), "index": float(row["index"]),
             "low": float(row["low"]), "high": float(row["high"])}
            for row in csv.DictReader(handle)
        ]

    published = [(r["year"], r["index"]) for r in rows if r["status"] == "published"]
    measured = [(r["year"], r["index"]) for r in rows if r["status"] in {"measured", "published"}][-4:]
    projected = [(r["year"], r["index"]) for r in rows if r["status"] == "projected"]
    band = [(r["year"], r["low"]) for r in rows if r["status"] == "projected"]
    band += [(r["year"], r["high"]) for r in reversed(rows) if r["status"] == "projected"]
    join = published[-1]

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" font-family="Georgia, serif">',
        f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
    ]

    for value in range(400, 1801, 200):
        y = sy(value)
        parts.append(
            f'<line x1="{LEFT}" y1="{y:.1f}" x2="{LEFT + PLOT_W}" y2="{y:.1f}" '
            f'stroke="#e6e8eb" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{LEFT - 12}" y="{y + 4:.1f}" text-anchor="end" font-size="13" '
            f'fill="{GREY}">{value}</text>'
        )

    for year in range(1990, 2036, 5):
        x = sx(year)
        parts.append(
            f'<line x1="{x:.1f}" y1="{TOP + PLOT_H}" x2="{x:.1f}" y2="{TOP + PLOT_H + 6}" '
            f'stroke="{GREY}" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{x:.1f}" y="{TOP + PLOT_H + 26}" text-anchor="middle" font-size="13" '
            f'fill="{GREY}">{year}</text>'
        )

    parts.append(
        f'<line x1="{LEFT}" y1="{TOP + PLOT_H}" x2="{LEFT + PLOT_W}" y2="{TOP + PLOT_H}" '
        f'stroke="{GREY}" stroke-width="1.2"/>'
    )
    parts.append(f'<polygon points="{path(band)}" fill="{BAND}" opacity="0.85"/>')
    parts.append(
        f'<path d="{path(published)}" fill="none" stroke="{NAVY}" stroke-width="2.4"/>'
    )
    parts.append(
        f'<path d="{path(measured)}" fill="none" stroke="{GREEN}" stroke-width="2.4"/>'
    )
    parts.append(
        f'<path d="{path(projected)}" fill="none" stroke="{GREEN}" stroke-width="2" '
        f'stroke-dasharray="7 5"/>'
    )
    parts.append(
        f'<line x1="{sx(join[0]):.1f}" y1="{TOP}" x2="{sx(join[0]):.1f}" '
        f'y2="{TOP + PLOT_H}" stroke="{GREY}" stroke-width="1" stroke-dasharray="3 4"/>'
    )
    parts.append(
        f'<text x="{sx(join[0]) + 8:.1f}" y="{TOP + 16}" font-size="12" fill="{GREY}">'
        f'CEPCI stops here</text>'
    )

    lx = LEFT + PLOT_W + 26
    for i, (label, colour, dash) in enumerate(
        [
            ("CEPCI, published", NAVY, None),
            ("GreenEarthX, measured", GREEN, None),
            ("GreenEarthX, projected", GREEN, "7 5"),
            ("Low to high band", BAND, None),
        ]
    ):
        y = TOP + 12 + i * 26
        if dash:
            parts.append(
                f'<line x1="{lx}" y1="{y}" x2="{lx + 26}" y2="{y}" stroke="{colour}" '
                f'stroke-width="2" stroke-dasharray="{dash}"/>'
            )
        elif label.startswith("Low"):
            parts.append(
                f'<rect x="{lx}" y="{y - 6}" width="26" height="12" fill="{colour}" '
                f'opacity="0.85"/>'
            )
        else:
            parts.append(
                f'<line x1="{lx}" y1="{y}" x2="{lx + 26}" y2="{y}" stroke="{colour}" '
                f'stroke-width="2.4"/>'
            )
        parts.append(
            f'<text x="{lx + 34}" y="{y + 4}" font-size="12" fill="#333">{label}</text>'
        )

    parts.append(
        f'<text x="{LEFT}" y="{TOP - 16}" font-size="15" fill="{NAVY}">'
        f'Plant cost index on the CEPCI scale, 1990-2035</text>'
    )
    parts.append("</svg>")

    OUT.write_text("\n".join(parts), encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
