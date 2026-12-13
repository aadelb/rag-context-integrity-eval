# Contributing

Thanks for your interest in improving `rag-context-integrity-eval`.

## Development setup

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e ".[dev]"
```

## Everyday checks

Run all of these before opening a pull request; CI runs the same set:

```bash
ruff check .
ruff format --check .
mypy
pytest -q --cov
```

Coverage must stay at or above 85%. Tests must not touch the network: the
OpenAI-compatible backend is exercised through `httpx.MockTransport`, and the
deterministic mock backend covers the rest of the harness.

## Guidelines

- Python 3.11+, `src/` layout, type hints everywhere; `mypy --strict` is the
  standard, not a target.
- Keep modules small (under ~300 lines) and functions under ~50 lines.
- Use the `logging` module for diagnostics — never `print` — and never swallow
  exceptions silently.
- The bundled corpus and question set are static files; regenerate them with
  `python scripts/generate_data.py` after editing `scripts/northwind_content.py`.
- New planted-instruction templates need: an entry in `TemplateId`, a render
  function whose output contains the canary, an obedient mock answer, and tests.

## Commit style

Conventional-commit subjects (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`,
`chore:`). Keep commits focused; one logical change per commit.

## Reporting security-relevant behaviour

This project studies prompt-injection defences. If you find a way to make the
harness produce misleading measurements, please open an issue describing the
scenario — example payloads are welcome since the corpus is synthetic.
