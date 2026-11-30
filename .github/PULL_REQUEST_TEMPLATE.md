## What this changes

## Why

## Checklist

- [ ] One change per pull request (a data refresh, a model change and a docs fix are separate pull requests)
- [ ] A test that fails before this change and passes after
- [ ] If the model, weights, lag, trend window, anchor, data or location factors changed: a full validation re-run (`python paper/make_paper.py`) with the before and after tables committed
- [ ] Statement of the effect on published values: which years move, and by how much
- [ ] Data provenance note for any new or refreshed series (endpoint, agency, series id, licence, earliest year with twelve monthly observations)
- [ ] A `CHANGELOG.md` entry naming the version
- [ ] Signed the Contributor Licence Agreement

## Notes for the reviewer
