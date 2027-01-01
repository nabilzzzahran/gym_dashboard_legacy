# Contributing

## Development setup

1. Create and activate a Python 3.11 virtual environment.
2. Install `requirements-dev.txt`.
3. Copy `.env.example` to `.env` and set environment variables in your shell.
4. Run the API with `python -m uvicorn app.main:app --reload`.

## Before opening a pull request

```bash
black app tests
isort app tests
flake8 app tests --max-line-length=88 --extend-ignore=E203,W503
mypy app --ignore-missing-imports
pytest --cov=app --cov-report=term-missing
```

Keep business calculations in pure functions where practical. Add tests for bug fixes and new endpoint behavior. Do not commit `.env`, local database files, or generated timestamped model artifacts.
