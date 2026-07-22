# Contributing

Thanks for helping improve `pylog-shipper`! 

## Setup
```bash
git clone https://github.com/MohammedAnasNathani/pylog-shipper
cd pylog-shipper
python -m venv .venv
. .venv/bin/activate
pip install -e ".[dev]"
pytest -q
```

## Workflow
1. Open or pick an issue (or file a new one with a clear problem statement).
2. Fork / branch from `main` using a descriptive branch name, e.g. `feat/add-file-sink`.
3. Make focused changes. Add or update tests for any new behavior.
4. Run `pytest -q` and make sure existing tests still pass.
5. Open a Pull Request. Reference the issue in the PR description.

## Style
- Keep the code small and readable.
- Public functions and classes get docstrings.
- No external runtime dependencies (dev dependencies are fine).

## Code of Conduct
Be respectful. This is a learning-friendly space.
