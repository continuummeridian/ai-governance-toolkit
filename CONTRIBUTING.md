# Contributing

- Discuss changes to tiering rules in an issue first: they affect every user.
- Keep rules readable — one line of plain English per rule.
- Add a parametrised test case for every rule change.
- `ruff check src tests` and `pytest -q` must pass.
- Example data must be synthetic. Never commit real system inventories.
