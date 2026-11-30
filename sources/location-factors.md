# Location factors

The index is on a United States basis, specifically a **US Gulf Coast** basis, which is the basis of the plant-cost correlations in the reference texts. To use it outside the United States, a cost is multiplied by a **location factor** for the target location:

```
cost_local(target year, location)
  = cost_US(source year) x G(target) / G(source) x LF(location)
```

A location factor is the relative construction cost of a plant at a location, measured against the US Gulf Coast (where the factor is 1.00 by definition). It captures local labour cost and productivity, local fabrication and materials, freight, duties and taxes.

## The shipped table

The factors are in `data/location_factors.csv`, generated from `greenearthx_index/constants.py`.

| Region | Location | Factor |
| --- | --- | ---: |
| United States | US Gulf Coast | 1.00 |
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

## Source

Towler, G., & Sinnott, R. (2022). *Chemical Engineering Design* (3rd ed.). Butterworth-Heinemann, Table 7.7, "Location factors".

The values are on a US Gulf Coast basis, the same basis as the plant-cost correlations used throughout this project.

## Caveats

These factors are **indicative**, and they should be replaced by project-specific data wherever it exists.

- They are **relative, not current**. The source values reflect relative construction costs at the time of publication, not the price level of a given year. The time dimension is carried by the index itself; the location factor carries only the place dimension.
- They **move with exchange rates** and local policy, so a factor can drift by several percent per year. The source text states this directly.
- They do not model **local content**. The China rows make this explicit: a plant built from imported equipment (1.12) and one built indigenously (0.61) have very different factors.
- A widely quoted rule of thumb adds about 10 percent per 1,000 miles from a major industrial or import centre (Bridgewater). It is mentioned for context, not applied here.

## How to use it

```python
from greenearthx_index import read_pinned, escalate_local

data = read_pinned("data/annual_series.csv")

# A 100 000 USD US-basis cost from 2022, in 2030 terms, located in Germany.
cost = escalate_local(100_000, 2022, 2030, "Germany", data)
```

The index ratio is the same for every location; the location factor is applied to the result. The band, where used, applies to the central value before the factor, and the same factor scales both edges.
