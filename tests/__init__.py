"""The GreenEarthX Index test suite.

Standard library only, no network, deterministic. Each file answers one
question about the index:

  test_model.py             is the index built correctly? (weights, controls, join, determinism)
  test_behavior.py          does it behave as documented? (gap filled, history untouched, band contract)
  test_validation.py        is the validation machinery coherent? (envelope monotone, skill against a baseline)
  test_assumptions.py       does ASSUMPTIONS.md still agree with the code?
  test_shipped_files.py     does a rebuild reproduce the shipped CSVs?
  test_consumer_contract.py does the exported file keep the format a cost model reads?
  test_docs.py              are the generated figures present and reproducible?
  test_locations.py         do the location factors and the localised path behave as documented?

Run them with:

    python -m unittest discover -s tests -t .
"""
