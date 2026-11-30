
# GreenEarthX Index

An open, reproducible plant-cost escalation index for chemical-process and energy projects, expressed on the CEPCI scale and defined for any target year up to 2035.

This repository is the complete, publishable package: the model, the pinned data, the tests, the full technical paper, the assumption log, the licences and the contribution rules.

## Objective

Capital cost in chemical-process and energy projects is escalated from one year to another with a plant cost index. The incumbent reference is the Chemical Engineering Plant Cost Index (CEPCI). It now has three problems for forward work:

1. **The open table stops at 2024.** After that year, the only source is a paid subscription.
2. **It is a current-value series.** Even a subscriber receives a present value, not a value for a target year.
3. **The alternatives are also closed.** Marshall and Swift, Nelson-Farrar, the DCCI and UCCI, and RSMeans are all subscription models; ENR and Eurostat construction indices are open but current-year only. None publishes a target-year series for chemical plant capital cost.

The result is a gap: **no open, forward-capable index exists for chemical plant capital cost**, so a study that escalates a 2015 quotation to a 2030 procurement year has no open target-year value and falls back on freezing the index or applying an assumed inflation rate, neither of which is measured.

This project offers one, with the method and the assumptions stated openly so that anyone can audit, reuse or improve it. The index is a two-factor model, calibrated on public United States data, joined exactly to published CEPCI history, and shipped with an uncertainty band measured on its own forecast errors.

- **The full research paper is** [`paper/GreenEarthX Index - Technical Paper.md`](<paper/GreenEarthX Index - Technical Paper.md>): methodology, every validation test and every metric.
- **The full assumption log is** [`ASSUMPTIONS.md`](ASSUMPTIONS.md): every choice, with its rationale, and a machine-readable core checked against the code.
- **The companion method paper is** *Escalation Rate for Chemical Engineering Process Plant* (GreenEarthX, 2026): the model and its economic argument.

## What this index is, and what it is not

It **is** an escalation basis: a ratio between two years, with a measured error band, defined for any year to 2035. It reproduces published CEPCI exactly up to 2024, extends it with public data, and states its own accuracy as both a fit and a forecast.

It **is not** a price forecast, a vendor quotation, or a measure of what a specific plant will cost. It carries no location factor, no technology adjustment and no operating cost. Those are scope limits, listed in `ASSUMPTIONS.md` (A-34 to A-38).

## Data and references

All inputs are free and public. Every value can be rebuilt from the series below.

| Input | Series | Provider | Reference |
| --- | --- | --- | --- |
| Steel | WPU1017 | BLS PPI | `sources/sources.md` |
| Machinery and instruments | WPU11 | BLS PPI | `sources/sources.md` |
| Electrical equipment | WPU117 | BLS PPI | `sources/sources.md` |
| Construction labour | CES2000000008 | BLS earnings | `sources/sources.md` |
| Engineering and supervision | PCU541330541330 | BLS PPI | `sources/sources.md` |
| Construction materials | WPUSI012011 | BLS PPI | `sources/sources.md` |
| Brent spot price | Europe Brent FOB | EIA | `sources/sources.md` |
| Published CEPCI, 1990-2024 | annual composite | University of Manchester GCED open table | `sources/cepci-history.md` |
| CEPCI 2002 weights | category shares | Vatavuk, Chem. Eng., Jan 2002 | `sources/cepci-2002-weights.md` |

The published CEPCI values to 2024 are used as the join point only; no value behind the publisher's subscription is redistributed. Full endpoints, access notes and failure modes are in [`sources/sources.md`](sources/sources.md).

## Method

Two factors. A weighted basket of six public cost series, multiplied by a lagged fuel-price cycle term.

```
G(t)          = InputCost(t) x (1 + beta x x(t))
InputCost(t)  = sum_i w_i x S_i(t) / S_i(2013)
x(t)          = Brent(t-1) / Brent(2013) - 1
F(a -> b)     = G(b) / G(a)
```

The weights are the CEPCI 2002 sub-index shares, the last composition the publisher documented in full, aggregated onto six public factors:

| Factor | Series | Weight |
| --- | --- | ---: |
| steel | WPU1017 | 0.3203 |
| labour | CES2000000008 | 0.2903 |
| engineering | PCU541330541330 | 0.1582 |
| machinery | WPU11 | 0.1502 |
| buildings | WPUSI012011 | 0.0460 |
| electrical | WPU117 | 0.0350 |

`beta` is the only fitted parameter: 0.0961, estimated once on 2013-2024 and then frozen (A-15, A-20). The join is scaled once so that 2024 equals 800.0 exactly, which leaves every historical ratio unchanged (A-21).

The forward path grows the basket at its 10-year trend, holds Brent flat, and keeps the cycle term constant (A-23 to A-27). The band is a measured error envelope, not a judgement (A-28 to A-33).

Every choice above is recorded in [`ASSUMPTIONS.md`](ASSUMPTIONS.md).

## Behaviour and guarantees

The index behaves as follows, and these behaviours are enforced by tests in [`tests/test_behavior.py`](tests/test_behavior.py):

- **It fills the gap that motivates it.** Target years past 2024 are defined, with no gap between years.
- **It leaves history untouched.** Any two published years reproduce the CEPCI ratio exactly, because the 2024 join is exact.
- **Its forward path is one rate compounded.** From 2028 to 2035 every year grows at the same +4.04%. 2027 steps +6.69% because of a one-time cycle transition. There are not nine independent yearly estimates; there is one scenario (A-25, A-27).
- **Its band always contains the central path and never narrows with the horizon.**
- **Its two exported files agree**, and reading them twice gives the same answer.

Escalation is a single ratio, nothing else:

```python
import csv

values = {int(r["year"]): float(r["cepci"]) for r in csv.DictReader(open("data/cepci_extended.csv"))}
escalated = 100_000 * values[2030] / values[2022]   # 2022 cost in 2030 terms
```

## Validation

The technical paper reports three quantities that are usually conflated, and keeps them apart:

| Question | Method | Result |
| --- | --- | --- |
| Does the structure capture plant cost? | same-year inputs, frozen beta, 2013-2024 | MAPE **1.41%**, RMSE 13.7 pts, bias +1.86, R² **0.981** |
| Is the parameter stable? | same-year inputs, beta refitted on prior years | MAPE **1.54%** against 4.76% for a naive one-year change |
| Would it have forecast? | all inputs projected, expanding origin, 2018-2023 | skill **-16.5%** at 1 year, **+24.4%** at 3, **+40.2%** at 6 |

Benchmarks are a random walk, historical drift, a log-linear trend, and the same basket with no cycle term. The honest headline is the one a vendor would not print: the index is **not** a one-year forecaster. It is beaten by a random walk at one and two years and beats it from three years onward, which is the horizon of a feasibility study. The band was likewise replaced after the earlier judgement band was shown to cover 50% of one-year outcomes and 0% at four years.

Every table, every metric and the sensitivity studies (weights, lag, trend window, sub-periods) are in [`paper/tables/`](paper/tables) and [`paper/metrics.json`](paper/metrics.json), generated by [`paper/make_paper.py`](paper/make_paper.py). No number in the paper is typed by hand.

## Results

| Item | Value |
| --- | --- |
| Range published | 1990 to 2035, annually |
| Restricted to open CEPCI | 1990 to 2024 (exact); 2025 and 2026 measured; 2027 to 2035 projected |
| 2025 check (only external test) | index 824.7 against published 812.8, +1.5% |
| 2030 central value | 1 078.0 (band 794.2 to 1 361.8) |
| 2035 central value | 1 314.4 (band 890.6 to 1 738.2) |
| Band half-width | 16.2% at 1 year, 26.3% at 2 to 6, 32.2% at 9 |

## Assumptions

Every assumption is in [`ASSUMPTIONS.md`](ASSUMPTIONS.md), grouped into data, weights, model, calibration, projection, band, scope and licensing, each with an id, the choice, and the rationale.

The core assumptions are machine-checked against the code by [`tests/test_assumptions.py`](tests/test_assumptions.py), so the log cannot disagree with the implementation:

```json assumptions
{
  "base_year": 2013,
  "anchor_year": 2024,
  "anchor_value": 800.0,
  "beta": 0.0961,
  "cycle_lag_years": 1,
  "trend_window_years": 10,
  "horizon_year": 2035,
  "band_floor_fraction": 0.05,
  "calibration_first_year": 2013,
  "calibration_last_year": 2024,
  "factor_count": 6
}
```

## Repository layout

```
GreenEarthX Index/
├── GreenEarthX Index.md          this document (becomes README.md on GitHub)
├── ASSUMPTIONS.md                every assumption, with a machine-checked core
├── CHANGELOG.md                  versioned record of every change
├── CITATION.cff                  how to cite the paper and the code
├── CONTRIBUTING.md               what a contribution must contain
├── SECURITY.md                   threat model and controls for publication
├── LICENSING.md                  why three licence layers, and the open-to-closed path
├── LICENSE / LICENSE-MODEL / LICENSE-DATA
├── pyproject.toml                installable package metadata
├── greenearthx_index/            the model
│   ├── constants.py              weights, published CEPCI, frozen parameters
│   ├── model.py                  basket, cycle term, join, projection
│   ├── validation.py             every study, and the band rule
│   ├── sources.py                BLS and EIA pull, pinned-vintage read/write
│   ├── csvio.py                  the five output writers
│   ├── cli.py                    build and check commands
│   └── __main__.py               python -m greenearthx_index
├── data/
│   ├── annual_series.csv         pinned vintage of the raw factor series
│   ├── greenearthx_index.csv     full series, band, status, published CEPCI
│   ├── cepci_extended.csv        year,cepci two-column table for a cost model
│   ├── sub_index_weights.csv     which CEPCI category feeds which factor
│   ├── cepci_sub_indices.csv     CEPCI's four sub-indices and their shares
│   └── annual_series_levels.csv  raw levels behind the index, for audit
├── paper/
│   ├── GreenEarthX Index - Technical Paper.md   the generated paper
│   ├── paper_template.md         the prose, with placeholders
│   ├── make_paper.py             builds the paper, the tables and metrics.json
│   ├── metrics.json              every computed statistic
│   └── tables/                   18 tables, markdown and CSV
├── sources/
│   ├── sources.md                every series, endpoint, licence, failure mode
│   ├── cepci-2002-weights.md     the published composition and the mapping
│   └── cepci-history.md          where the history comes from and why it ends
├── tests/                        see the next section
└── docs/
    ├── make_figure.py            chart generator, standard library only
    └── index-vs-cepci.svg        the chart above
```

## Tests

The suite is standard-library only, runs offline in about ten seconds, and is deterministic. Each file answers one question:

| File | Question it answers |
| --- | --- |
| [`test_model.py`](tests/test_model.py) | Is the index built correctly? Weights, controls, exact join, determinism. |
| [`test_behavior.py`](tests/test_behavior.py) | Does it behave as documented? Gap filled, history untouched, band contract. |
| [`test_validation.py`](tests/test_validation.py) | Is the validation machinery coherent? Envelope monotone, skill against a baseline. |
| [`test_assumptions.py`](tests/test_assumptions.py) | Does `ASSUMPTIONS.md` still agree with the code? |
| [`test_shipped_files.py`](tests/test_shipped_files.py) | Does a rebuild reproduce the shipped CSVs byte for byte? |
| [`test_consumer_contract.py`](tests/test_consumer_contract.py) | Does the exported file keep the format a cost model reads? |

```
python -m unittest discover -s tests -t .
```

A run that fails a control test should not be published: the controls in `test_model.py` are what detect an input series that changed meaning.

## Reproducibility

```
python -m greenearthx_index check             # controls only, writes nothing
python -m greenearthx_index build             # rebuild from the pinned data
python -m greenearthx_index build --refresh   # refetch from BLS and EIA first
python -m unittest discover -s tests -t .     # the full test suite
python paper/make_paper.py                    # regenerate the paper and its tables
python docs/make_figure.py                    # regenerate the chart
```

The model has no random component; the sensitivity study is seeded; the paper generator refuses to build if a placeholder cannot be resolved or a test fails. A rebuild from the pinned data reproduces the shipped files, which `test_shipped_files.py` enforces.

## Limitations

- **No one-year skill.** Against a random walk the index loses at one and two years. Use it at the horizon where it was validated.
- **US cost basis, capital only.** Non-US equipment needs a location factor; operating costs need separate escalation.
- **2002 weights.** The 2021 revision is proprietary. The Monte Carlo over the weights spans 0.96% to 5.41% in-sample MAPE at the loosest scale, so the result is stable, but a future revision is the most valuable single update.
- **2021 is the known miss.** A supply-chain shock is a cost push, not a demand pull, and a fuel-price term cannot see it.
- **2026 is a partial year**, computed on 10 of 12 monthly observations. It firms up around February 2027.

The full threat-to-validity table is in the paper, section 7.5.

## Next steps

The index is honest about its own limits, and each limit is a defined improvement. These are the enhancements a future version should target, in rough order of value.

1. **Add a freight and logistics term.** The single largest known defect: the fuel term cannot see the 2021-class supply-chain dislocation. The companion paper found a freight term cuts that miss from about 20% to about 6.5%. It is not shipped because a clean public freight series with the required history is not yet identified.
2. **Extend the input history before 2013.** The base year is 2013, so the forecast backtest has at most six origins per horizon. A longer factor history would allow a 2001-2024 backtest and a materially tighter, more defensible band.
3. **Move to a probabilistic formulation.** A state-space or Bayesian version would produce a genuine predictive interval instead of an error envelope fitted on the same errors it describes (A-33).
4. **Add a location-factor layer.** The index is US-basis. A mapping to European and North African cost levels is the natural extension for the projects this work supports.
5. **Refresh the weights if a public revision ever appears.** The 2002 composition is the last fully published one; a later revision would remove the main structural uncertainty (A-09).
6. **Widen the benchmark set.** Add a construction-cost index (ENR, Eurostat) as a cross-check on the level, and a second fuel series, to test the cycle term against an alternative driver.

These are listed so that a reader can see exactly where the model is expected to improve, rather than treating the current version as final.

## Licensing

Three layers, three licences, because code, method and data have different users.

| Layer | Licence | Why |
| --- | --- | --- |
| Code and architecture | Apache 2.0 ([`LICENSE`](LICENSE)) | Patent grant and trademark clause; permits a closed derivative. |
| Model specification and derived index | CC BY 4.0 ([`LICENSE-MODEL`](LICENSE-MODEL)) | A commercial user must state where the index came from. |
| Input data | Public domain (US government) plus CC BY 4.0 on the compilation ([`LICENSE-DATA`](LICENSE-DATA)) | The series are free by law; the compilation carries attribution. |

An open release cannot be revoked for a version already published. A closed edition later is possible only if the project holds the rights to every contribution, which is why contributions require a signed CLA ([`LICENSING.md`](LICENSING.md)). The name "GreenEarthX Index" is a trademark and is not licensed: a fork may keep the code and must rename a modified series.

## Contributing and security

[`CONTRIBUTING.md`](CONTRIBUTING.md) states exactly what a contribution must contain: one change per pull request, a failing-then-passing test, a full validation re-run with before-and-after tables for any model change, a data provenance note, a changelog entry, and a signed CLA. The 2024 anchor is not negotiable; no new runtime dependency is accepted without a written justification.

[`SECURITY.md`](SECURITY.md) names the threat model plainly. The package is standard-library only, with no credential and no user data, so the realistic risks are disclosure of internal references, a secret in git history, and a malicious contribution, each with its control. No value behind a subscription is redistributed.

## Citation

See [`CITATION.cff`](CITATION.cff). Cite the paper and the code separately, and state that the values are produced by the GreenEarthX Index and not by CEPCI.

![Index against published CEPCI, 1990 to 2035](docs/index-vs-cepci.svg)
