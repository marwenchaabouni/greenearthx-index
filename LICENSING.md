# Licensing

This project is licensed in three layers, because the code, the method and the data are separate works with separate users.

## The three layers

| Layer | Files | Licence |
| --- | --- | --- |
| Code and architecture | `greenearthx_index/`, `tests/`, `docs/`, `paper/make_paper.py`, `pyproject.toml` | Apache License 2.0 ([`LICENSE`](LICENSE)) |
| Model specification and derived index | `paper/`, `GreenEarthX Index.md`, `data/greenearthx_index.csv`, `data/cepci_extended.csv` | CC BY 4.0 ([`LICENSE-MODEL`](LICENSE-MODEL)) |
| Input data | `data/annual_series.csv`, `data/annual_series_levels.csv`, `data/sub_index_weights.csv`, `data/cepci_sub_indices.csv` | Public domain plus CC BY 4.0 on the compilation ([`LICENSE-DATA`](LICENSE-DATA)) |

## What each licence allows

- **Apache 2.0 (code).** Use, modification, distribution and commercial use, with attribution. It includes an express patent grant and does not grant the project name.
- **CC BY 4.0 (specification and derived index).** Use, modification and commercial use, with attribution.
- **Public domain plus CC BY 4.0 (data).** The source series are works of the US government and are redistributed without restriction. The compilation carries the CC BY 4.0 attribution requirement.

## Why Apache 2.0 for the code and not MIT

Both licences are permissive and allow commercial use. Apache 2.0 adds two terms that suit a numerical method used in capital estimates. It grants a patent licence, so a contributor cannot later assert a patent over the implementation. It also withholds the project name, so a fork cannot be published as "GreenEarthX Index". MIT is silent on both points.

## Releasing a future version under a different licence

A licence cannot be revoked for a version already published. Every recipient of version 1.0 may use it under Apache 2.0 and CC BY 4.0 indefinitely.

A future version may be released under a different licence, including a commercial one, only if the project holds sufficient rights to every contribution it contains. Contributions are therefore accepted under a Contributor Licence Agreement (see [`CONTRIBUTING.md`](CONTRIBUTING.md)), which grants the project the right to relicense. Contributors retain their copyright.

## Contributor Licence Agreement

The CLA used by this project grants a perpetual, worldwide, royalty-free, irrevocable copyright licence, a patent licence, and the right to relicense the contribution, including under a proprietary licence. Contributors keep their copyright. The Apache Software Foundation Individual CLA and the Harmony templates are suitable bases.

## Trademarks

"GreenEarthX" and "GreenEarthX Index" are trademarks of GreenEarthX and are not granted by any licence in this repository. A fork may reuse the code and the data under their licences. A modified index must be published under a different name.

"The Chemical Engineering Plant Cost Index" and "CEPCI" are trademarks of Access Intelligence LLC. This project is not affiliated with, endorsed by, or sponsored by Access Intelligence LLC. Published CEPCI values up to 2024 are reproduced as factual reference data; no value behind the publisher's subscription is redistributed; and the derived series must not be labelled CEPCI.

## Third-party material

No third-party code is vendored. The input series are redistributed under their public-domain status and are attributed in [`sources/sources.md`](sources/sources.md) and [`LICENSE-DATA`](LICENSE-DATA). A future dependency must be permissively licensed, pinned, and recorded here.
