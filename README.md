
# GreenEarthX Index

An open, reproducible plant-cost escalation index for chemical-process and energy projects. It is expressed on the CEPCI scale and it is defined for any target year up to 2035.

`Version 1.0.0` · `Data vintage 2026-11` · `99 tests` · `Python 3.10+` · `Apache-2.0 code / CC BY 4.0 index`

## Start here

| I want to ... | Open |
| --- | --- |
| Understand the method in full | [Technical paper](<paper/GreenEarthX Index - Technical Paper.md>) |
| See every decision and why | [Assumption log](ASSUMPTIONS.md) |
| Use the values right away | [`data/cepci_extended.csv`](data/cepci_extended.csv) |
| Escalate to a non-US location | [Location factors](#location-factors) and [`data/location_factors.csv`](data/location_factors.csv) |
| See where each number comes from | [`sources/sources.md`](sources/sources.md) |
| Check the numbers myself | [Tests](#check-it-yourself) and [`paper/metrics.json`](paper/metrics.json) |
| Know the licence | [Licensing](#licensing) and [`LICENSING.md`](LICENSING.md) |
| See what changed | [`CHANGELOG.md`](CHANGELOG.md) |

## What this is

A cost index turns a cost observed in one year into the equivalent cost in another year. Only the ratio between two years matters. This index gives that ratio for any pair of years from 1990 to 2035.

It is built from free public data, it reproduces published CEPCI exactly up to 2024, and from 2025 onward it is a projection with an explicit range.

## What it is not

- Not a price forecast. It escalates a cost you already have; it does not predict what a specific plant will cost.
- Not capital and operating. It covers capital only; operating costs need a separate index.
- Not location-specific. It is on a United States Gulf Coast basis; other locations need a location factor.
- Not more accurate than it claims. At one-year horizons it is no better than a random walk, and it says so.

## How it works

Two factors. A weighted basket of six public cost series, multiplied by a lagged fuel-price cycle term.

```
G(t)          = InputCost(t) x (1 + beta x x(t))
InputCost(t)  = sum_i w_i x S_i(t) / S_i(2013)
x(t)          = Brent(t-1) / Brent(2013) - 1
F(a -> b)     = G(b) / G(a)          <- escalation is this ratio
```

The weights are the CEPCI 2002 sub-index shares, the last composition the publisher documented in full.

| Factor | Series | Weight |
| --- | --- | ---: |
| steel | WPU1017 | 0.3203 |
| labour | CES2000000008 | 0.2903 |
| engineering | PCU541330541330 | 0.1582 |
| machinery | WPU11 | 0.1502 |
| buildings | WPUSI012011 | 0.0460 |
| electrical | WPU117 | 0.0350 |

`beta = 0.0961`, fitted once on 2013-2024 and then frozen, so a data revision cannot move a published value. The extension is scaled once so that **2024 = 800.0 exactly**, which leaves every historical ratio unchanged.

## The architecture

Every box below is a file in this repository.

```mermaid
flowchart TB
    subgraph DATA[Public data, free]
        BLS[BLS API: six cost series]
        EIA[EIA: Brent spot price]
        MAN[Manchester: CEPCI 1990 to 2024]
    end
    subgraph CODE[greenearthx_index]
        SRC[sources.py: fetch and pin the vintage]
        CONST[constants.py: weights and frozen values]
        MODEL[model.py: basket, cycle term, join, project]
        VAL[validation.py: every study and the band]
        LOC[locations.py: location factors]
        CSV[csvio.py: export the series and the tables]
        CLI[cli.py: build and check]
    end
    subgraph RESULT[Outputs]
        SERIES[greenearthx_index.csv]
        DROPIN[cepci_extended.csv]
        LOCS[location_factors.csv]
        PAPER[Technical paper and 19 tables]
    end
    BLS --> SRC
    EIA --> SRC
    MAN --> CONST
    SRC --> MODEL
    CONST --> MODEL
    VAL --> MODEL
    SRC --> CSV
    MODEL --> CSV
    LOC --> CSV
    CSV --> SERIES
    CSV --> DROPIN
    CSV --> LOCS
    MODEL --> PAPER
    VAL --> PAPER
    CLI --> MODEL
```

The pipeline, in one line of data flow:

```mermaid
flowchart LR
    A[BLS and EIA data] --> B[pin annual_series.csv]
    B --> C[weighted basket of six factors]
    C --> D[times cycle term, join at 2024]
    D --> E[project to 2035 with a measured range]
    E --> F[export the CSVs]
    E --> G[generate the paper and tables]
```

## Does it work?

One figure shows the result. The three checks behind it are one click away.

![The series and the range, 1990 to 2035](docs/index-vs-cepci.svg)

*History is published CEPCI, unchanged. 2025 and 2026 are measured from public data. 2027 to 2035 are projected, with a range.*

| Question | Answer | Figure |
| --- | --- | --- |
| Does the structure capture plant cost? | 1.41 percent mean error, R squared 0.981 | [`docs/fit.svg`](docs/fit.svg) |
| Would it have forecast? | behind a random walk at 1 and 2 years, ahead from 3 years | [`docs/skill.svg`](docs/skill.svg) |
| Is the range real? | it is the worst error the method actually made | [`docs/envelope.svg`](docs/envelope.svg) |

| Quantity | Result |
| --- | --- |
| Fit to history, 2013-2024 | 1.41 percent mean error, R squared 0.981 |
| Tracking with rolling parameters | 1.54 percent, against 4.76 percent for a naive change |
| Forecast skill against a random walk | -16.5 percent at 1 year, +24.4 percent at 3 years |
| 2025 check (the only external test) | index 824.7 against the derived 2025 reference 812.8, +1.5 percent |

Every figure is regenerated by `python docs/make_figure.py`.

## The uncertainty band, in plain words

Every projected year has three numbers:

- a **central value**, the best single estimate,
- a **low value** and a **high value**, the range around it.

The span from low to high is the **band**. It is not a guarantee and not a confidence level. It is built from the largest error the method actually made when it was tested against the past, so it grows with the distance into the future.

A worked example for 2030:

| | Value | Meaning |
| --- | ---: | --- |
| Central | 1078 | the single best estimate |
| Low | 794 | the lower edge of the range |
| High | 1362 | the upper edge of the range |

So the honest reading is: "the 2030 index is most likely near 1078, and it has stayed within roughly 794 to 1362 in every test we ran on the past." If you need a single number, use the central value and state the range beside it.

The exact edges for every year are in [`data/greenearthx_index.csv`](data/greenearthx_index.csv) (columns `low` and `high`).

## The series at a glance

| Year | Central | Low | High | Status |
| --- | ---: | ---: | ---: | --- |
| 2024 | 800.0 | 800.0 | 800.0 | published, the join |
| 2025 | 824.7 | 824.7 | 824.7 | measured |
| 2026 | 897.1 | 897.1 | 897.1 | measured, partial year |
| 2027 | 957.1 | 802.4 | 1111.8 | projected |
| 2030 | 1078.0 | 794.2 | 1361.8 | projected |
| 2035 | 1314.4 | 890.6 | 1738.2 | projected |

The full series from 1990 to 2035 is in [`data/greenearthx_index.csv`](data/greenearthx_index.csv). Two columns hold reference values from the incumbent, and they are kept apart: `cepci_published` carries a CEPCI value only where the publisher has published one, which is 2024 and earlier; `cepci_reference` carries the 2025 level implied by the publisher's stated +1.6% rate, which is derived and not a printed figure. No derived value is ever placed in the published column.

## Location factors

The index is on a **US Gulf Coast** basis, the basis of the plant-cost correlations in the standard reference texts. To use it elsewhere, escalate as usual and multiply by a **location factor** for the target location:

```
cost_local(target year, location)
  = cost_US(source year) x G(target) / G(source) x LF(location)
```

A location factor is the relative construction cost at a location against the US Gulf Coast, where the factor is 1.00. The shipped table is in [`data/location_factors.csv`](data/location_factors.csv); the provenance and the caveats are in [`sources/location-factors.md`](sources/location-factors.md).

| Region | Location | Factor |
| --- | --- | ---: |
| United States | US Gulf Coast (basis) | 1.00 |
| United States | US Midwest | 1.02 |
| United States | US East Coast | 1.04 |
| United States | US West Coast | 1.07 |
| Canada | Canada (Ontario) | 1.00 |
| Canada | Canada (Fort McMurray) | 1.60 |
| Latin America | Mexico | 1.03 |
| Latin America | Brazil | 1.14 |
| Europe | United Kingdom | 1.02 |
| Europe | Germany | 1.11 |
| Europe | France | 1.13 |
| Europe | Italy | 1.14 |
| Europe | Netherlands | 1.19 |
| Europe | Russia | 1.53 |
| Middle East | Middle East | 1.07 |
| Asia Pacific | India | 1.02 |
| Asia Pacific | Southeast Asia | 1.12 |
| Asia Pacific | China (imported) | 1.12 |
| Asia Pacific | China (indigenous) | 0.61 |
| Asia Pacific | Japan | 1.26 |
| Asia Pacific | Australia | 1.21 |

Source: Towler, G., & Sinnott, R. (2022). *Chemical Engineering Design* (3rd ed.), Table 7.7.

The factors are **indicative** and carry the place dimension only; time is carried by the index. They move with exchange rates and local content, so replace them with project-specific data where one exists. This is stated as assumption A-43 to A-45 in [`ASSUMPTIONS.md`](ASSUMPTIONS.md).

```python
from greenearthx_index import read_pinned, escalate_local

data = read_pinned("data/annual_series.csv")
cost = escalate_local(100_000, 2022, 2030, "Germany", data)   # a 2022 US-basis cost, in 2030 Germany terms
```

## Use it

No dependency beyond the standard library.

```bash
python -m greenearthx_index check             # run the controls, write nothing
python -m greenearthx_index build             # rebuild from the pinned data
python -m greenearthx_index build --refresh   # refetch from BLS and EIA first
```

Escalating a cost is one ratio:

```python
import csv

values = {int(r["year"]): float(r["cepci"]) for r in csv.DictReader(open("data/cepci_extended.csv"))}
escalated = 100_000 * values[2030] / values[2022]   # a 2022 cost, in 2030 terms
```

## Check it yourself

Everything in this repository is reproducible from the pinned data. Nothing is hand-entered.

| Check | Where |
| --- | --- |
| Run the full test suite (99 tests, offline) | `python -m unittest discover -s tests -t .` |
| Rebuild the index and see the controls | `python -m greenearthx_index check` |
| Regenerate the paper and every table | `python paper/make_paper.py` |
| Regenerate the figures | `python docs/make_figure.py` |
| Read every computed statistic | [`paper/metrics.json`](paper/metrics.json) |
| Read every table as CSV | [`paper/tables/`](paper/tables) |
| Inspect the location factors | [`data/location_factors.csv`](data/location_factors.csv) |
| See continuous integration | [`.github/workflows/tests.yml`](.github/workflows/tests.yml) runs the suite and the controls on every push |

The tests are organised by question:

| File | Question it answers |
| --- | --- |
| [`test_model.py`](tests/test_model.py) | Is the index built correctly? Weights, controls, exact join, determinism. |
| [`test_behavior.py`](tests/test_behavior.py) | Does it behave as documented? |
| [`test_locations.py`](tests/test_locations.py) | Do the location factors and the localised path behave as documented? |
| [`test_validation.py`](tests/test_validation.py) | Is the validation machinery coherent? |
| [`test_assumptions.py`](tests/test_assumptions.py) | Does the assumption log still agree with the code? |
| [`test_shipped_files.py`](tests/test_shipped_files.py) | Does a rebuild reproduce the shipped files? |
| [`test_docs.py`](tests/test_docs.py) | Are the figures present and reproducible? |
| [`test_consumer_contract.py`](tests/test_consumer_contract.py) | Does the exported file keep the format a cost model reads? |

A failed control test means an input series changed meaning. That run should not be used.

## What is in the box

| Path | What it is |
| --- | --- |
| `greenearthx_index/` | The model: `constants`, `model`, `validation`, `locations`, `sources`, `csvio`, `cli` |
| `data/` | The pinned inputs and the outputs, including both CSVs and the location factors |
| `paper/` | The technical paper, its template, its generator, `metrics.json`, 19 tables |
| `sources/` | Where every number comes from, the 2002 weights, the location factors |
| `tests/` | Eight files, 99 tests, offline |
| `docs/` | The figure generator and the four figures |
| `ASSUMPTIONS.md` | Every assumption, with a machine-checked core |
| `.github/` | The test workflow, the pull-request template, the issue templates |
| `CODE_OF_CONDUCT.md`, `LICENSING.md`, `CONTRIBUTING.md`, `SECURITY.md` | The code of conduct, the three licence layers, the contribution rules, the threat model |

## Limitations

- No one-year skill. Against a random walk the index loses at one and two years.
- United States cost basis, capital only. Other locations need a location factor, which is indicative.
- The weights are the 2002 composition, the last publicly documented set.
- 2021 is a known miss. A supply-chain shock is a cost push, and a fuel-price term cannot see it.
- 2026 is a partial year, computed on 10 of 12 monthly observations.

## Next steps

1. Add a freight and logistics term, which cuts the 2021-class error from about 20 percent to about 6.5 percent.
2. Extend the input history before 2013, for a longer backtest and a tighter range.
3. Replace the indicative location factors with a derived, time-varying layer.
4. Move to a probabilistic formulation, for a real predictive interval.
5. Refresh the weights if a public revision appears.

## Licensing

| Layer | Licence |
| --- | --- |
| Code and architecture | Apache 2.0 ([`LICENSE`](LICENSE)) |
| Model specification and derived index | CC BY 4.0 ([`LICENSE-MODEL`](LICENSE-MODEL)) |
| Input data | Public domain plus CC BY 4.0 on the compilation ([`LICENSE-DATA`](LICENSE-DATA)) |

All three licences allow commercial use with attribution. The code licence adds a patent grant and withholds the project name. An open release cannot be revoked for a version already published; a future version may be released under a different licence only if the project holds the rights to every contribution, which is why contributions require a signed CLA. Full detail in [`LICENSING.md`](LICENSING.md).

## Contributing, security, citation

- [`CONTRIBUTING.md`](CONTRIBUTING.md): what a pull request must contain, and the rules that are not negotiable.
- [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md): the Contributor Covenant.
- [`SECURITY.md`](SECURITY.md): the threat model and the recommended repository settings.
- [`CITATION.cff`](CITATION.cff): how to cite the paper and the code.

The test suite and the controls run on every push through [`.github/workflows/tests.yml`](.github/workflows/tests.yml).

Cite the paper and the code separately, and state that the values are produced by the GreenEarthX Index and not by CEPCI.
