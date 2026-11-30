# Changelog

All notable changes to this project are recorded here. The format follows Keep a Changelog, and the version follows semantic versioning. A change to the model, the weights, the lag, the trend window or the anchor is a version change, never a silent edit, because the published values must stay reproducible at the version that produced them.

## 1.0.0 - 2026-11-30

First public version.

### Added

- Two-factor specification on the CEPCI scale: a weighted basket of six public BLS series (steel, machinery, electrical, labour, engineering, buildings) multiplied by a lagged Brent cycle term with a single frozen coefficient, beta = 0.0961.
- Published CEPCI history 1990-2024, measured extension 2025-2026, and a projected path to 2035, joined exactly at the anchor year so that every historical escalation is unchanged.
- `greenearthx_index` package: constants, model, sources, csvio, validation, cli. Standard library only.
- Validation layer: in-sample fit, contemporaneous rolling-beta backtest, multi-horizon forecast backtest against four benchmarks, weight Dirichlet sensitivity across five concentration scales, lag and trend-window sensitivity, sub-period stability, beta stability, growth-rate agreement, and forward-path decomposition.
- Measured error envelope replacing the previous judgement band, extended beyond the observed horizon by a square-root rule with a 5 per cent floor.
- Technical paper generated from the model (`paper/paper_template.md` plus `paper/make_paper.py`), with 18 tables written to `paper/tables/` as both markdown and CSV, and every computed statistic in `paper/metrics.json`.
- Assumption log (`ASSUMPTIONS.md`) recording every data, weight, model, calibration, projection, band, scope and licensing choice, with a machine-readable core checked against `greenearthx_index/constants.py` by `tests/test_assumptions.py`.
- Test suite of 81 tests, standard library only and offline, covering construction and controls, the documented behaviour of the index, the invariants of the validation layer, the agreement between the assumption log and the code, shipped-file reproduction, and the consumer contract of the exported CSV. The suite layout is described in `tests/__init__.py` and in the README.
- README states the objective (no open forward index exists for chemical plant capital cost), the behaviour and guarantees of the index, and a prioritised next-steps section for future enhancements.
- Three licence layers: Apache 2.0 for code and architecture, CC BY 4.0 for the model specification and the derived index, public domain plus CC BY 4.0 on the compilation for the input data.
- Contribution rules, security policy and citation metadata.

### Changed

- The projection band is no longer a judgement rule (basket growth plus or minus two points, fuel multiplied by 0.75 and 1.25). That band covered 50 per cent of one-year outcomes and none of the four-year outcomes when run against the historical record. It is replaced by an envelope measured on the rule's own forecast errors: 16.16 per cent at one year, 26.33 per cent at two to six years, rising to 32.24 per cent at nine.
- The forward path is documented as one basket rate compounded after a single cycle transition in 2027, rather than as a year-by-year forecast.

### Notes

- The one-year and two-year forecast skill against a random walk is negative on the pinned vintage. The index is a medium-horizon instrument and the paper states this openly rather than reporting only the fit.
- Published CEPCI values to 2024 are used as factual reference data and as the join point. No value behind the publisher's subscription is redistributed, and the derived series must not be labelled CEPCI.
