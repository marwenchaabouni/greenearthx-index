# CEPCI 2002 weights, and how they map to the six factors

The index does not invent its weights. It reuses the last openly documented composition of CEPCI and maps each published category onto one public series.

## The published composition

Source: Vatavuk, W. M. (2002), "Updating the CE Plant Cost Index", *Chemical Engineering*, January 2002, pp. 62-70.

| CEPCI 2002 category | Sub-index | Weight |
| --- | --- | --- |
| Heat exchangers and tanks | equipment | 0.171 |
| Process machinery | equipment | 0.065 |
| Pipes, valves, fittings | equipment | 0.096 |
| Process instruments | equipment | 0.053 |
| Pumps and compressors | equipment | 0.032 |
| Electrical equipment | equipment | 0.035 |
| Structural supports and misc. | equipment | 0.053 |
| Construction labour | construction labour | 0.290 |
| Engineering and supervision | engineering and supervision | 0.158 |
| Buildings (materials and contractors) | buildings | 0.046 |
| **Total** | | **0.999** |

The total is 0.999, not 1.000, because the published table rounds each share. The builder divides every weight by 0.999 before use.

Aggregated into the four sub-indices the magazine publishes:

```
CEPCI = 0.505 x Equipment + 0.290 x ConstructionLabour + 0.158 x EngineeringSupervision + 0.046 x Buildings
```

## Mapping to the six public series

| CEPCI 2002 categories | Factor | BLS series | Raw weight | Normalised |
| --- | --- | --- | --- | --- |
| heat exchangers and tanks + pipes, valves, fittings + structural supports | steel | WPU1017 | 0.171 + 0.096 + 0.053 = 0.320 | 0.3203 |
| process machinery + pumps and compressors + process instruments | machinery | WPU11 | 0.065 + 0.032 + 0.053 = 0.150 | 0.1502 |
| electrical equipment | electrical | WPU117 | 0.035 | 0.0350 |
| construction labour | labour | CES2000000008 | 0.290 | 0.2903 |
| engineering and supervision | engineering | PCU541330541330 | 0.158 | 0.1582 |
| buildings | buildings | WPUSI012011 | 0.046 | 0.0460 |
| | | | **0.999** | **1.0000** |

Three mappings are worth defending, because a reader will check them first.

- **Heat exchangers, pipes, valves and structural supports all sit in one steel series.** Each of those categories is dominated by fabricated metal, and the BLS steel mill products index is the closest public series to that cost. Splitting them into three separate steel series would add no information, since they move together.
- **Machinery, pumps and instruments share one series.** WPU11 covers machinery and equipment broadly. The narrower pump and compressor series were discontinued by BLS in 2007, which is the same problem the magazine itself reported and resolved in 2018.
- **Construction labour uses average hourly earnings, not an employment cost index.** The broader employment cost index includes benefits and non-wage costs, which CEPCI's labour sub-index does not. Earnings are the closer match.

## What this version of the weights is not

- **It is not the current CEPCI composition.** The magazine revised the basket again in 2021. That revision is proprietary, so its weights are unavailable. The 2002 set is the last one published in full.
- **The "equipment is about 61%" figure circulating in textbooks is the pre-2002 weighting.** It is not this basket. The 2002 equipment share is 0.505.
- **The weights are stale by construction.** The paper tests this directly: a Dirichlet Monte Carlo over the weights, 2,000 draws, puts the out-of-sample mean absolute deviation between 2.0% and 5.3% (median 3.6%). The index is stable to weight perturbation, but a future revision of the composition is the single most valuable update anyone could make to it.
