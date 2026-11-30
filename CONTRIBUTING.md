# Contributing

This repository publishes a number that other people put into capital estimates. Contributions are welcome and the bar is high, because a wrong value is worse than a missing feature.

## Before you start

- Open an issue describing the change and why the current behaviour is wrong or insufficient. A pull request that arrives without a discussed issue is likely to be closed with a request to open one.
- One change per pull request. A data refresh, a model change and a documentation fix are three pull requests.
- Read `LICENSING.md` first. Code is Apache 2.0, the specification and derived index are CC BY 4.0, the input data are public domain with an attribution requirement.

## The contribution licence

Every contribution requires a signed Contributor Licence Agreement before merge. The CLA grants the project a perpetual, irrevocable, worldwide, royalty-free licence, including the right to relicense the contribution, while you keep your copyright. Without it the project cannot offer a commercial edition later, and a single unsigned contribution removes that option permanently.

Sign-off alone (a `Signed-off-by` line) is not sufficient.

## What a pull request must contain

1. **A test that fails before the change and passes after.** A change without a test is a request, not a contribution.
2. **A full re-run of the validation suite** (`python paper/make_paper.py`), with the regenerated tables attached or committed, when the change touches the model, the weights, the lag, the trend window, the anchor or the data.
3. **A statement of the effect on published values.** Say which years move and by how much. A silent change to a published index breaks every study that used it.
4. **A data provenance note** for any new or refreshed series: the exact endpoint, the agency, the series id, the licence, and the earliest year with twelve monthly observations.
5. **A changelog entry** naming the version.

## Rules that are not negotiable

- **No new runtime dependency** without a written justification in the issue. The package is deliberately standard-library only; that is what makes it auditable and installable anywhere.
- **No change to the 2024 anchor.** The join is the reason historical escalations do not move. Changing it invalidates every previous result.
- **No paywalled data.** An input series must be public, citable, and free to redistribute. A subscription series cannot enter the model, even as a comparison table, without an explicit legal note in the issue.
- **No redistribution of CEPCI values past 2024.** The historical table to 2024 is factual reference data. Anything behind the publisher's subscription stays out.
- **The pinned data file is the record.** A refresh replaces it in a dedicated commit with the diff shown, never inside a model change.
- **Determinism.** A seeded study must stay seeded, and a rebuild from the pinned data must reproduce the shipped files byte for byte. The test suite enforces this.

## Changing the method

A change to the weight vector, the cycle lag, the trend window, the anchor, or the functional form is a new version of the index, not a patch. It requires:

- a written rationale with the economic or statistical argument,
- the before and after validation tables,
- a version bump of the minor or major number,
- a note in `CHANGELOG.md` stating that values from that version onward are not comparable with earlier ones.

Values already published keep their version. The repository does not rewrite the past.

## Code style

- Python 3.10 or newer, standard library only.
- Type hints on public functions.
- Docstrings that state the reason for a choice, not just the mechanics.
- No emoji, no exclamation marks, no marketing language in code, tests or docs.

## Review

Two things get checked beyond the code: does the number remain reproducible, and does the claim match the evidence. A sentence that overstates the accuracy of the index will be sent back, even if the code is correct.
