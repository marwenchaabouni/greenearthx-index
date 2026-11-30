# Assumption log

Every choice behind the GreenEarthX Index is recorded here, whether it is a data source, a calibration decision, a scope limit or a modelling assumption. The purpose is plain: a researcher or an engineer who wants to challenge the index should be able to find the exact assumption that drives the answer, and change it in the code if they disagree.

The values marked "code" are enforced by `tests/test_assumptions.py`, which reads the machine-readable block below and fails if any of them drifts from `greenearthx_index/constants.py`. The log therefore cannot silently disagree with the implementation.

## Machine-readable core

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
  "factor_count": 6,
  "location_basis_region": "US Gulf Coast"
}
```

## 1. Data assumptions

| ID | Assumption | Choice | Rationale and impact |
| --- | --- | --- | --- |
| A-01 | Published CEPCI source | University of Manchester GCED open table, 1990-2024, accessed 2026-04-07 | The only open mirror of the published history. It is the join point; it adds no new value. |
| A-02 | Last open CEPCI year | 2024 | The publisher stopped printing the index in September 2024. Anything later is subscription-only and is not redistributed. |
| A-03 | 2025 reference level | 812.8, derived as 800.0 x 1.016 | The publisher stated only the rate (+1.6%) in a free abstract. The level is arithmetic, used only as an external check, never as an input, and never placed in the published-CEPCI column. |
| A-04 | Input cost factors | Six BLS series: WPU1017 (steel), WPU11 (machinery), WPU117 (electrical), CES2000000008 (construction labour), PCU541330541330 (engineering services), WPUSI012011 (construction materials) | Public, free, monthly, with the required history. Detail in `sources/sources.md`. |
| A-05 | Cycle price | EIA Europe Brent Spot Price FOB, annual mean | Fuel price is a common demand driver of both green and grey energy projects, so it proxies whole-sector EPC capacity tightness rather than shifting demand between technologies. |
| A-06 | Annual aggregation | Mean of the twelve monthly observations | Matches how the incumbent defines its annual value. |
| A-07 | Partial years | A year with fewer than twelve monthly observations is flagged partial and is never used as the terminal year of a trend | Prevents a half-year mean from being read as an annual level. |
| A-08 | Pinned vintage | The committed data files are the record. A refresh replaces them in a dedicated, diffed commit | A revision appears as a diff, never as a silent change in a published index. Data vintage: 2026-11; latest complete year 2025, latest partial year 2026. |

## 2. Weight construction

| ID | Assumption | Choice | Rationale and impact |
| --- | --- | --- | --- |
| A-09 | Weight source | CEPCI 2002 category shares (Vatavuk, 2002), aggregated onto six factors and normalised | The last composition the publisher documented in full. The raw shares total 0.999 because the table rounds. |
| A-10 | Metal categories share one series | Heat exchangers and tanks, pipes/valves/fittings, and structural supports all use the steel series | They are dominated by fabricated metal cost; separate series would move together and add no information. |
| A-11 | Equipment categories share one series | Process machinery, pumps and compressors, and process instruments all use the machinery series | The narrow pump and compressor indices were discontinued; this is the same resolution the publisher used in 2018. |
| A-12 | Labour proxy | Average hourly earnings for construction (CES2000000008), not a broader employment-cost index | The broader index includes benefits, which the CEPCI labour sub-index does not. |
| A-13 | Engineering proxy | PPI for engineering services (PCU541330541330) | The closest public proxy for engineering and supervision. It is the weakest link in the mapping and is stated as such. |

## 3. Model assumptions

| ID | Assumption | Choice | Rationale and impact |
| --- | --- | --- | --- |
| A-14 | Functional form | G(t) = G0 x Basket(t) x (1 + beta x x(t)) | Two factors, multiplicative. The cycle term scales the whole capital cost, which is the intended behaviour of a tight supply chain. |
| A-15 | Cycle variable | x(t) = Brent(t-1) / Brent(2013) - 1, one-year lag | A price signal, an investment decision and the resulting supply-chain pressure are separated by about a year. |
| A-16 | Scale | Only ratios between two years carry meaning; the scale is arbitrary | A cost index is a ratio machine. Setting the base to 2013 is not part of the definition, only of the calibration. |
| A-17 | Identification | beta is estimated by a no-intercept regression of the basket residual on the lagged fuel change | The join absorbs the level, so no intercept is needed. |
| A-18 | Identification caveat | A single regressor; beta absorbs EPC margins, freight and the 2021 dislocation | A high beta proves co-movement, not causation. The structural argument is in the companion paper. |

## 4. Calibration and join

| ID | Assumption | Choice | Rationale and impact |
| --- | --- | --- | --- |
| A-19 | Calibration window | 2013-2024, twelve annual observations | As long as the pinned input vintage allows. |
| A-20 | Cycle coefficient | beta = 0.0961, frozen | Freezing keeps a past escalation reproducible when monthly data are revised. The builder re-fits it each run as a control. |
| A-21 | Join with history | The measured extension is scaled once so that 2024 equals 800.0 exactly | The anchor is a published value; the join is exact by construction, so no historical ratio moves. |
| A-22 | Anchor stability | The 2024 anchor never moves | A study that escalated with the published series gets the same answer after this package exists. |

## 5. Projection assumptions

| ID | Assumption | Choice | Rationale and impact |
| --- | --- | --- | --- |
| A-23 | Basket growth | The basket grows at its 10-year trend, measured on the last ten complete years (+4.04%/yr) | A single, public, recomputable rate. The window is a judgement, tested at 5, 8, 10 and 12 years. |
| A-24 | Fuel path | Brent is held flat at the latest available annual mean (2026 provisional, 96.6 USD/bbl) | No published fuel forecast is used; a flat path is the neutral assumption and the band carries the rest. |
| A-25 | Cycle transition | The cycle term is constant from the first projected year onward | Because the term is lagged, the switch from measured to flat fuel produces one level step in 2027 and none afterwards. |
| A-26 | Horizon | 2035 | A normal planning horizon for a plant. Beyond it the number is not defensible. |
| A-27 | No mean reversion | The model has no reversion and no fuel cycle in the forward path | Deliberate minimalism: fewer unfounded parameters. This makes the forward series one rate compounded, stated openly. |

## 6. Band assumptions

| ID | Assumption | Choice | Rationale and impact |
| --- | --- | --- | --- |
| A-28 | Band source | Measured error envelope: running maximum of the rule's own absolute relative forecast error per horizon | Replaces an earlier judgement band that covered 50% of one-year outcomes and 0% at four years. |
| A-29 | Band floor | 5% | Prevents a small sample from producing an unrealistically narrow band. |
| A-30 | Horizon extension | sqrt(h / h_max) beyond the observed horizon | The standard scaling of cumulative forecast error. |
| A-31 | Monotonicity | The envelope is monotone in horizon; edges are not clamped across horizons | A longer horizon must not carry a narrower band. Edges can be non-monotone because the underlying envelope is. |
| A-32 | Normal-times variant | The 2020 origin is excluded, so the 2021 shock does not define the band | Both variants ship; the choice is the user's judgement about the next decade. |
| A-33 | Band validity | The envelope is fitted on the same errors it describes, so it is conservative and not an out-of-sample interval | Stated plainly rather than hidden. |

## 7. Scope and limits

| ID | Assumption | Choice | Rationale and impact |
| --- | --- | --- | --- |
| A-34 | Geography | United States cost basis | The inputs are US producer prices and US wages. Non-US equipment requires a location factor, exactly as with CEPCI. |
| A-35 | Cost scope | Capital only | Operating costs (utilities, feedstocks) require separate indices. |
| A-36 | Nature | An escalation basis, not a price forecast | It gives a ratio between two years, with a measured band. It does not price a specific plant. |
| A-37 | Backward horizon | Cost practice advises against using a plant cost index more than about five years back | The package projects further on purpose; the band, not the point value, is what makes that defensible. |
| A-38 | Trademark | CEPCI is a trademark of Access Intelligence LLC; the derived series must not be labelled CEPCI | No paywalled value is redistributed. This is an independent series expressed on the CEPCI scale for continuity. |

## 8. Provenance and licensing

| ID | Assumption | Choice | Rationale and impact |
| --- | --- | --- | --- |
| A-39 | Code licence | Apache 2.0 | Patent grant and trademark clause; permits a closed derivative. |
| A-40 | Specification and derived-index licence | CC BY 4.0 | A commercial user must state where the index came from. |
| A-41 | Data licence | Public domain (US government) plus CC BY 4.0 on the compilation | The source series are free by law; the compilation carries attribution. |
| A-42 | Reversibility | An open version cannot be revoked; a future closed edition is possible only with a CLA on every contribution | Stated in `LICENSING.md` and enforced in `CONTRIBUTING.md`. |

## 9. Location factors

| ID | Assumption | Choice | Rationale and impact |
| --- | --- | --- | --- |
| A-43 | Cost basis | The index is on a US Gulf Coast basis, matching the basis of the plant-cost correlations in the reference texts | Any other location needs a location factor applied to the escalated result. |
| A-44 | Location-factor source | Towler & Sinnott (2022), *Chemical Engineering Design*, 3rd ed., Table 7.7 | A published, citable table on a US Gulf Coast basis, the same basis as the plant-cost correlations in the reference texts. |
| A-45 | Location-factor nature | Indicative relative construction costs, not current-year values and not time-varying | They carry the place dimension only; time is carried by the index. They move with exchange rates and local content and should be replaced by project-specific data where available. |

## 10. Provenance of the reference values

| ID | Assumption | Choice | Rationale and impact |
| --- | --- | --- | --- |
| A-46 | Separate published from derived | `cepci_published` carries a value only where CEPCI has published one, which is 2024 and earlier; the derived 2025 level lives in its own column, `cepci_reference` | A derived number is never presented as a published one. `tests/test_model.py` enforces the separation, so a derived value cannot re-enter the published column. |
