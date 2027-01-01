# Validation report

Validation performed while preparing this package:

| Check | Result |
|---|---|
| Pytest suite | **37 passed** |
| Application coverage | **89.55%** (project threshold: 80%) |
| `python -m compileall -q app tests` | Passed |
| Fresh SQLite startup and create-user → log-set → graph API flow | Passed |
| Dashboard route, `/docs`, `/health` | Passed |
| Dashboard JavaScript syntax (`node --check`) | Passed |
| `pyproject.toml` parse | Passed |
| GitHub Actions, Docker Compose, Render Blueprint, pre-commit YAML syntax parse | Passed |

## Not verified in this environment

- The application was tested with Python 3.13.5; the CI workflow is configured for Python 3.11, but that exact interpreter was not available here.
- Black, isort, flake8, and mypy were not installed in the validation environment, so their commands were not executed locally. They are configured in `requirements-dev.txt`, pre-commit, and GitHub Actions.
- Docker/Compose and a PostgreSQL server were not run. The local API smoke test used SQLite.
- MLflow is an optional extra and was not installed or exercised.
- No GitHub commit/push, hosted database, or public deployment was performed.
- Model training was tested with synthetic feature rows. A real model cannot be trained until sufficient consecutive-week workout history has been logged.

The tests cover application logic and API behavior; they do not substitute for running the CI workflow and deployment steps in your own GitHub and hosting accounts.
