# Sources

Every input of the index, where it comes from, and what its terms are. The rule this folder follows: if a series cannot be fetched or read without paying, it does not enter the index.

## The factor series

| Factor | BLS ID | Exact title | Layer | Weight | Access |
| --- | --- | --- | --- | --- | --- |
| steel | WPU1017 | PPI commodity, steel mill products | input | 0.3203 | BLS public API v2, no key |
| machinery | WPU11 | PPI commodity, machinery and equipment | input | 0.1502 | BLS public API v2, no key |
| electrical | WPU117 | PPI commodity, electrical machinery and equipment | input | 0.0350 | BLS public API v2, no key |
| labour | CES2000000008 | Average hourly earnings of production and nonsupervisory employees, construction | input | 0.2903 | BLS public API v2, no key |
| engineering | PCU541330541330 | PPI industry, engineering services | input | 0.1582 | BLS public API v2, no key |
| buildings | WPUSI012011 | PPI special index, construction materials | input | 0.0460 | BLS public API v2, no key |
| brent | Europe Brent spot FOB | daily spot, USD/bbl | cycle | not weighted | EIA public page |

Endpoint used for the six BLS series:

```
POST https://api.bls.gov/publicAPI/v2/timeseries/data/
{"seriesid": [...], "startyear": "2013", "endyear": "2026"}
```

Without a registration key the API returns at most 10 years per request and at most 25 series. The module therefore issues two overlapping pulls, 2013-2022 and 2017-2026, and merges them. With a key the limit rises to 20 years; the code does not need it.

Brent is read from the weekly spot table on the EIA page, averaged to a month, then to a year. The page is parsed with a regular expression, so a layout change breaks the pull loudly rather than quietly producing a short series.

## Licensing

| Source | Status | Consequence |
| --- | --- | --- |
| BLS series | US government work, public domain | free to fetch, store, redistribute |
| EIA spot prices | US government work, public domain | free to fetch, store, redistribute |
| CEPCI 1990-2024 | published values, trademark of Access Intelligence LLC | used as a historical reference and as the join point; the numbers are widely republished as facts, the name is not ours |
| CEPCI 2025 and later | paywalled | not redistributed, not used as an input |
| CEPCI 2025 rate | publisher abstract, free | only the rate (+1.6% on 2024) is public; the level 812.8 is derived and carried in `cepci_reference`, never in `cepci_published` |
| Location factors | published table (Towler & Sinnott, 2022, Table 7.7) | an indicative external input, attributed in `location-factors.md` |

This is why the index is built from the six series and not from CEPCI: the inputs are free, and the result can be published without touching anyone's subscription.

## Location factors

The location-factor table is an external input, not a result of the index. Its source, basis and caveats are documented in [`location-factors.md`](location-factors.md), and it is generated into `data/location_factors.csv` by the build.

## What is deliberately not used

- **FRED.** The reference paper pulls every series through FRED. FRED mirrors the same BLS and EIA series, so the values are identical, but its CSV endpoint is not reliably reachable from every network and it adds a middleman with its own availability. The builder goes to the primary sources instead. The FRED series IDs are kept in the paper for traceability.
- **Natural gas (Henry Hub, DHHNGSP).** Carried in the paper as a candidate cycle driver. Brent was selected; gas is not an input to the index.
- **Proprietary capital cost indices.** DCCI, UCCI, Nelson-Farrar and RSMeans all require a subscription, and none publishes a forward series, so none can serve as a forward escalation basis.

## Failure modes and what to do

| Symptom | Cause | Action |
| --- | --- | --- |
| `BLS API refused the request` | rate limit or malformed series id | wait, retry; if a series was discontinued, find the replacement in the BLS PPI updates and record it in this file |
| `EIA page layout changed` | the weekly table markup moved | re-derive the regex against the page, bump the pinned data |
| control deviation above 2% | a series was rebased or redefined | stop, compare the pinned data with the live pull year by year before publishing anything |
| `no pinned data at ...` | first run without `--refresh` | run `python -m greenearthx_index build --refresh` once |

## Pinned vintage

`data/annual_series.csv` is the exact annual series used to build the published CSVs, with a `partial` flag per year. A release should always ship it: it makes the output reproducible without network access, and it makes a silent data revision visible as a diff.
