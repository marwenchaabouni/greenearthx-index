# Security policy

## What this repository is

A Python package that reads CSV files, performs arithmetic and writes CSV files. It has no runtime dependency outside the standard library, no network client in the model path, no build step that downloads anything, and no user data.

The realistic risks are therefore not remote code execution. They are disclosure, provenance and integrity.

## Threat model

| Threat | Likelihood | Control |
| --- | --- | --- |
| Code execution through a dependency | Low | No third-party runtime dependency is declared in `pyproject.toml`; a new one requires a written justification and is pinned |
| Secret leakage through git history | Low | The repository has a clean history with no `.env`, no credential, and the package reads no environment variable |
| Internal references in the published text | Low | A publication check scans for absolute paths and internal note names before release |
| Malicious contribution | Medium | Required review, the CLA, and a rule that a model change ships with before-and-after validation tables |
| Impersonation of the series | Low | The trademark clause in `LICENSING.md` requires a fork to rename a modified series |
| Supply-chain attack through CI | Low | CI runs the test suite only and holds no deployment credential; fork pull requests never receive secrets |

## Repository settings

The following are enabled on the public repository:

- **Branch protection on `main`**: force pushes and branch deletion are blocked, and the rules apply to administrators as well.
- **Secret scanning and push protection**: a credential that matches a known pattern is blocked before it is pushed.
- **Dependabot alerts and security updates**: a vulnerable action or dependency is surfaced in the Security tab, and a fix pull request is opened.
- **Private vulnerability reporting**: the private channel used by the reporting section below.

The following are recommended as the project gains contributors:

- Require a pull request with one approving review before merging to `main`.
- Require the `tests` workflow to pass before merging.
- Require a code owner to review changes to `greenearthx_index/` and `data/`.
- Require signed commits and the CLA check.

## Out of scope

- The accuracy of the index. That is a modelling question, documented in the [technical paper](<paper/GreenEarthX Index - Technical Paper.md>) and reported openly, including where the index is worse than a naive benchmark.
- The correctness of the upstream public data. A revision at BLS or EIA is handled by the pinned vintage and appears as a diff.
- The behaviour of downstream software that loads the exported CSV. The package guarantees the format, not the consumer.

## Reporting a vulnerability

Open a private security advisory, or contact the maintainer named in [`CITATION.cff`](CITATION.cff). Do not open a public issue.

Include the affected version, the command that triggers the problem, and the expected result. A response is targeted within five working days.

## Supported versions

The current minor version receives fixes. Older versions are not patched, because a published index value must stay reproducible at the version that produced it. A fix is released as a new version with a changelog entry.
