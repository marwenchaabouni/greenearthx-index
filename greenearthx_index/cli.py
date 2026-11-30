"""Command line entry point.

    python -m greenearthx_index build            rebuild from the pinned data
    python -m greenearthx_index build --refresh  refetch from BLS and EIA first
    python -m greenearthx_index check            run the controls, write nothing
"""

from __future__ import annotations

import argparse
import pathlib

from .constants import BETA, FACTORS, HORIZON
from .csvio import (
    write_levels,
    write_location_factors,
    write_series,
    write_sub_indices,
    write_two_column,
    write_weights,
)
from .model import build
from .sources import fetch_annual, read_pinned, write_pinned
from .validation import error_envelope

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PINNED = DATA / "annual_series.csv"


def _report(result, envelope) -> None:
    print(f"beta fixed {BETA:+.4f}   beta recomputed {result.beta_check:+.4f}")
    print(
        f"control 2013-2024: MAD {result.mad * 100:.2f}%   "
        f"worst {result.max_dev * 100:+.2f}% in {result.max_dev_year}"
    )
    print(f"basket trend {result.basket_growth * 100:+.2f}%/yr")
    print(
        f"band half-width, measured on the backtest: "
        + "  ".join(f"h{h} {envelope[h] * 100:.1f}%" for h in range(1, 10))
    )
    print(
        f"last complete year {result.last_complete}   latest {result.latest} "
        f"(partial)   Brent {result.brent_latest:.1f} USD/bbl"
    )
    print()
    print("year  index    low     high    status       cepci published")
    for row in result.rows[-12:]:
        print(
            f"{row['year']}  {row['index']:7.1f} {row['low']:7.1f} {row['high']:7.1f}   "
            f"{row['status']:<12s} {row['cepci_published']}"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="greenearthx_index", description=__doc__)
    parser.add_argument("command", choices=["build", "check"])
    parser.add_argument("--refresh", action="store_true", help="refetch from BLS and EIA")
    parser.add_argument("--data", type=pathlib.Path, default=PINNED, help="pinned series file")
    parser.add_argument("--out", type=pathlib.Path, default=DATA, help="output directory")
    parser.add_argument("--horizon", type=int, default=HORIZON, help="last projected year")
    args = parser.parse_args(argv)

    if args.refresh:
        data = fetch_annual()
        if args.command == "build":
            write_pinned(data, args.data)
            print(f"pinned data refreshed: {args.data}")
    else:
        if not args.data.exists():
            raise SystemExit(
                f"no pinned data at {args.data}; run with --refresh once to create it"
            )
        data = read_pinned(args.data)

    envelope = error_envelope(data)
    result = build(data, horizon=args.horizon, band=envelope)
    _report(result, envelope)

    if args.command == "check":
        return 0

    args.out.mkdir(parents=True, exist_ok=True)
    write_series(result, args.out / "greenearthx_index.csv")
    write_two_column(result, args.out / "cepci_extended.csv")
    write_weights(args.out / "sub_index_weights.csv")
    write_sub_indices(args.out / "cepci_sub_indices.csv")
    write_levels(data, args.out / "annual_series_levels.csv")
    write_location_factors(args.out / "location_factors.csv")
    print()
    print(f"wrote 6 files to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
