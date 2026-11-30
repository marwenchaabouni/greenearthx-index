# Security policy

## What this repository is

A Python package that reads CSV files, performs arithmetic, and writes CSV files. It has no runtime dependency outside the standard library, no network client in the model path, no build step that downloads anything, and no user data.

That shapes the threat model. The realistic risks are not remote code execution. They are disclosure, provenance and integrity.

## Threat model

| Threat | Realistic? | Why | Control |
| --- | --- | --- | --- |
| Code execution through a dependency | Low | No third-party runtime dependency is allowed; `pyproject.toml` declares none | A new dependency requires a written justification and is pinned by hash; `CONTRIBUTING.md` forbids it by default |
| Secret leakage through git history | Medium | Once a commit is public, removal does not undo it | The repository starts from a clean history; no `.env`, no credentials, and the package reads no environment variable |
| Internal references in the published text | Medium | Author notes and absolute paths are easy to carry over from a working folder | A publication check greps for absolute paths, internal note names and personal names before the first push |
| Malicious contribution | Medium | The package produces a number that enters capital estimates | Required review, the CLA, tests in CI without secrets, and a rule that a model change ships with before and after validation tables |
| Impersonation of the series | Medium | A modified index published under this name would carry this project's credibility | The trademark clause in `LICENSING.md`; forks must rename a modified series |
| Supply-chain attack through CI | Low | CI runs the test suite only, holds no deployment credential | Fork pull requests never receive secrets; workflows use the minimum permission set |

## Controls expected on the hosting organisation repository

These are ordinary settings, not project-specific work, and they are listed so that a reviewer can confirm them rather than assume them.

- Branch protection on `main`: no direct push, one approving review, required status check on the test suite.
- Required review by a code owner for `greenearthx_index/` and `data/`.
- Signed commits encouraged; the CLA check as a required status.
- Secret scanning and dependency alerts enabled at the organisation level.
- A private channel for the security contact below, never a public issue.

## What is explicitly out of scope

- The accuracy of the index. That is a modelling question, documented in the technical paper, and reported openly, including where the index is worse than a naive benchmark. It is not a security issue.
- The correctness of the upstream public data. A revision at BLS or EIA is handled by the pinned vintage and shows up as a diff.
- The behaviour of downstream software that loads the exported CSV. The package guarantees the format, not the consumer.

## Reporting a vulnerability

Report privately to the maintainer named in `CITATION.cff`, or through the organisation's private security channel. Do not open a public issue.

Include the version, the command that triggers the problem, and what you expected. A response is targeted within five working days.

## Supported versions

The current minor version receives fixes. Older versions are not patched, because a published index value must stay reproducible at the version that produced it; a fix ships as a new version with a changelog entry.
