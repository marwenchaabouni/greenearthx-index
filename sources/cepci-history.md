# The published CEPCI values, and why the series has to be extended

## What CEPCI is

A dimensionless escalation index with base 1957-1959 = 100. A value near 800 means the plant-cost basket has risen to roughly eight times its late-1950s level. It is a change factor, never an absolute price: only ratios between two years carry meaning.

It is measured, not forecast. The annual value is the mean of the twelve monthly readings.

## Where the historical table comes from

`greenearthx_index/constants.py` carries CEPCI 1990-2024, taken from the University of Manchester GCED open table, accessed 7 April 2026:

- https://www.training.itservices.manchester.ac.uk/public/gced/CEPCI.html

That table itself stops at 2024 and marks the last year as estimated from monthly data. It is a reliable mirror of the published history, not a source of new values.

## Why the open series stops at 2024

- The publisher, Access Intelligence LLC, **stopped printing the index in September 2024**. It is no longer in the magazine, print or online.
- Current values are sold through a subscription of roughly 699 to 900 USD per year depending on billing.
- Annual values for 2025 onward are therefore published but not openly available.

## The one open data point past 2024

The 2025 annual average is described in the free abstract of the publisher's own announcement, 2 April 2026:

> Boosted by inflationary pressures, the 2025 annual average value for the Chemical Engineering Plant Cost Index® edged 1.6% higher than the previous year's annual average, reversing the past two years of decreases.

https://www.chemengonline.com/inflationary-pressures-push-2025-cepci-annual-average-higher-than-2024

Read carefully, this gives a **rate, not a level**: 2025 is +1.6% on 2024. Applying it to 800.0 gives 812.8, which is arithmetic, not a printed figure. The constants module records it as a reference with that exact caveat, never uses it as an input, and it is carried in a separate column from the published values so it is never presented as a published CEPCI level. Its role is one out-of-sample check: the index returns 824.7 for 2025, about 1.5% above that derived reference.

## What this means for anyone escalating a cost

A study that needs to escalate a 2015 quote to a 2030 procurement year cannot use published CEPCI, because the target year does not exist in any open table. It has three options: freeze at 2024 and accept a silent understatement, apply a flat inflation assumption with no basis, or use an index that is defined for the target year. This package is the third option.

## Trademark

The Chemical Engineering Plant Cost Index is a registered trademark of Access Intelligence LLC. The GreenEarthX index is a different series expressed on the same scale so that historical values remain comparable. It should not be labelled CEPCI anywhere, and no open CEPCI value past 2024 is redistributed by this package.
