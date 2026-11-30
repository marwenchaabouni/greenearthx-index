# Licensing

Three layers, three licences. They are separate on purpose: code, method and data have different users and different risks.

| Layer | Files | Licence | Why this one |
| --- | --- | --- | --- |
| Code and architecture | `greenearthx_index/`, `tests/`, `docs/`, `paper/make_paper.py`, `pyproject.toml` | Apache License 2.0 (`LICENSE`) | Patent grant, trademark clause, attribution, permits a closed derivative |
| Model specification and derived index | `paper/`, `GreenEarthX Index.md`, `data/greenearthx_index.csv`, `data/cepci_extended.csv` | CC BY 4.0 (`LICENSE-MODEL`) | Attribution is the point: a commercial user must say where the index came from |
| Input data | `data/annual_series.csv`, `data/annual_series_levels.csv`, `data/sub_index_weights.csv`, `data/cepci_sub_indices.csv` | Public domain (US government) plus CC BY 4.0 on the compilation (`LICENSE-DATA`) | The source series are free by law; the compilation carries attribution |

## Why Apache 2.0 and not MIT

Both are permissive and both allow commercial use. Apache 2.0 adds two things a company adopting this package needs.

The patent grant. A contributor cannot later assert a patent over the implementation they contributed. MIT is silent on patents, which is the wrong silence for a numerical method used in capital estimates.

The trademark clause. The licence grants copyright and patent rights, and explicitly does not grant rights to the project name. That is what stops a fork from being published as "GreenEarthX Index".

## Can the project go closed later

Not for anything already published. An open licence is irrevocable for the version it covers: everyone who received version 1.0 under Apache 2.0 may use, modify and redistribute it under those terms forever. Nothing in this repository can change that, and nothing should try.

What is possible is a split: the current version stays open, and a future version with additional work is released commercially. That path has one hard requirement, and it is legal rather than technical.

**The project must hold the rights to every line in the closed version.** If one external contributor adds ten lines without assigning or licensing their contribution broadly enough, those ten lines block the commercial release or force a rewrite. This is why `CONTRIBUTING.md` requires a Contributor Licence Agreement rather than only a sign-off.

If you would rather never deal with a CLA, the alternative is to keep a single permanent open licence and accept that a closed edition is off the table. That is a legitimate choice. It is not reversible once contributions arrive.

## What the CLA has to say

A CLA suitable for this project grants the project a perpetual, worldwide, royalty-free, irrevocable copyright licence, a patent licence, and the right to relicense the contribution under any licence the project chooses, including a proprietary one. The contributor keeps their copyright. The Apache Software Foundation's Individual CLA and the Harmony templates are both acceptable bases.

## Trademarks

"GreenEarthX" and "GreenEarthX Index" are trademarks of GreenEarthX. Neither licence grants them.

A fork may keep the code and the data under their licences, and must rename the series if it changes the method, the weights, the anchor or the data vintage. Presenting a modified index as "GreenEarthX Index" is the one thing the licences do not permit, and it is the reason the trademark clause exists.

"The Chemical Engineering Plant Cost Index" and "CEPCI" belong to Access Intelligence LLC. This project is not affiliated with them. The historical values up to 2024 are reproduced as factual reference data, no paywalled value is redistributed, and the derived series must not be labelled CEPCI in anything published.

## Third-party material

No third-party code is vendored. The input series are redistributed under their public-domain status and are attributed in `sources/sources.md` and `LICENSE-DATA`. If a dependency is ever added, it must be permissively licensed, pinned, and recorded here with its licence.
