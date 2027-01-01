# 🏋️ Gym Progress Dashboard

![CI](https://github.com/nabilzzzahran/gym-dashboard/actions/workflows/ci.yml/badge.svg)

A multi-user strength-training tracker and MLOps portfolio project. It records workout sets by lift variant, compares planned and actual Big-3 volume, tracks RPE deviation, and includes a baseline next-session weight model with model metadata and prediction monitoring.

**Repository:** https://github.com/nabilzzzahran/gym-dashboard  
**API docs:** run locally and visit <http://127.0.0.1:8000/docs>.

## Features

- Multi-user athlete profiles and workout-set logging.
- Pydantic validation at the API boundary.
- SQLAlchemy ORM with SQLite by default and PostgreSQL through `DATABASE_URL`.
- Server-side volume calculation (`sets × reps × weight`).
- Planned-versus-actual weekly volume for Squat, Bench, and Deadlift families.
- Separate actual-volume and RPE-deviation histories for each lift variant.
- Thin Jinja2 dashboard with dependency-free Canvas charts.
- Structured application logs and centralized unhandled-error responses.
- Pytest unit/API tests, coverage gate, formatting, linting, and type checking.
- GitHub Actions CI, Docker, Docker Compose, and a Render Blueprint template.
- ML feature engineering, a Linear Regression baseline, timestamped joblib model artifacts, cached inference, prediction logging, and a simple drift check.
- Optional MLflow experiment tracking (`pip install -e ".[mlflow]"`).

## Architecture

```mermaid
flowchart TD
    Browser[Browser dashboard] --> API[FastAPI routers]
    Client[API clients] --> API
    API --> Schemas[Pydantic schemas]
    API --> CRUD[CRUD layer]
    CRUD --> ORM[SQLAlchemy ORM]
    ORM --> DB[(SQLite / PostgreSQL)]
    API --> Calc[Pure analytics functions]
    Calc --> Graphs[Graph JSON]
    DB --> Features[Shared ML feature builder]
    Features --> Train[Training CLI]
    Train --> Artifact[Versioned joblib + latest.joblib]
    Artifact --> Predict[Inference endpoint]
    Predict --> Monitor[Prediction log + drift check]
```

## Quick start (Windows PowerShell)

```powershell
# From the cloned gym-dashboard folder
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
Copy-Item .env.example .env
python -m uvicorn app.main:app --reload
```

Open:

- Dashboard: <http://127.0.0.1:8000/>
- Interactive API documentation: <http://127.0.0.1:8000/docs>
- Health check: <http://127.0.0.1:8000/health>

On macOS/Linux, activate with `source .venv/bin/activate`.

The application creates missing tables at startup for this learning project. For production schema evolution, use Alembic migrations rather than relying on `Base.metadata.create_all()`.

## API outline

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Liveness check |
| `POST` | `/users` | Create an athlete profile |
| `GET` | `/users` | List athlete profiles |
| `GET` | `/users/{user_id}` | Retrieve one profile |
| `POST` | `/users/{user_id}/sessions` | Log a workout set |
| `GET` | `/users/{user_id}/sets` | List the user's logged sets |
| `GET` | `/users/{user_id}/graphs/summary` | Big-3 family planned-versus-actual volume |
| `GET` | `/users/{user_id}/graphs/{variant}` | Variant-level actual volume and RPE deviation |
| `POST` | `/users/{user_id}/predict/{variant}` | Predict the next-session top-set weight |

Example user payload:

```json
{
  "name": "Squek",
  "age": 25,
  "squat_1rm": 210,
  "bench_1rm": 90,
  "deadlift_1rm": 240,
  "body_weight": 74
}
```

Example set payload:

```json
{
  "week": 1,
  "day": 1,
  "variant": "Squat",
  "sets": 3,
  "reps": 5,
  "weight": 147,
  "planned_rpe": 7,
  "actual_rpe": 8,
  "note": "Smooth reps"
}
```

The API calculates volume itself; clients must not provide a volume value.

## Dataset scope and interpretation

The supplied workbook export includes:

- Detailed planned set rows for **Week 1**.
- Planned total weekly volume for Squat, Bench, and Deadlift for **all 12 weeks**.
- The lift-variant pools and the variants present in the program.
- An RPE-to-percentage reference table and a default demo profile.

It does **not** include the full detailed set-by-set plan for Weeks 2–12. The seed module therefore retains only the Week-1 detailed rows and the supplied 12-week family totals. `build_planned_exercises(week=2)` intentionally raises an error instead of relabelling Week-1 sets as later weeks.

There are source-data discrepancies in the visible Week-1 details. The listed set rows sum to **9,526 kg Squat**, **3,690 kg Bench**, and **4,756 kg Deadlift**, while the Dataset tab reports **10,159 kg**, **6,599 kg**, and **6,007 kg**, respectively. The differences are 633 kg, 2,909 kg, and 1,251 kg. Both source representations are preserved and tests document these differences. Verify the original spreadsheet before reconciling them.

Because only family totals are supplied for the full 12 weeks, the dashboard uses those totals for Big-3 planned-versus-actual charts. Variant charts show actual volume and RPE deviation; the app does not invent variant-level planned volumes.

`app/data_pipeline.py` can read a normalized Excel table with columns `week`, `day`, `variant`, `sets`, `reps`, and `weight` (optional columns: `family`, `planned_rpe`, `is_accessory`). The supplied sheet's merged/presentation layout needs its original XLSX and a dedicated extraction mapping before it can be parsed directly.

## Tests and code quality

```powershell
pytest --cov=app --cov-report=term-missing
black --check app tests
isort --check-only app tests
flake8 app tests --max-line-length=88 --extend-ignore=E203,W503
mypy app --ignore-missing-imports
```

Install Git hooks after installing development requirements:

```powershell
pre-commit install
pre-commit run --all-files
```

The project targets Python 3.11 and aims for at least 80% application coverage. CI runs formatting checks, import sorting, lint, type checking, and tests on pushes and pull requests.

## Docker

```powershell
docker compose up --build
```

This starts the FastAPI app at <http://localhost:8000> and a PostgreSQL service. The local compose credentials are for development only; change them before exposing the stack outside your machine.

To run only the API with local SQLite, use the Quick start above.

## Train and serve the baseline model

Log enough consecutive weeks for one lift variant first. The supervised feature builder turns Week N features into a target of Week N+1's top-set weight. It uses the same feature code for training and inference to reduce train/serve skew.

```powershell
python -m app.ml.train --user-id 1 --variant "Squat"
```

The script writes:

- `models/next_weight_<timestamp>.joblib` — versioned model artifact.
- `models/latest.joblib` — stable serving path.

The generated binary artifacts are gitignored by default. Keep them in a model store or deliberately publish the exact `latest.joblib` artifact needed for deployment. A prediction endpoint returns HTTP 503 until a model exists, and HTTP 409 when the selected variant has insufficient history.

```powershell
# Optional tracking; install first with: pip install -e ".[mlflow]"
python -m app.ml.train --user-id 1 --variant "Squat" --mlflow
mlflow ui
```

The model is a learning baseline, not a strength coach. Its recommendation should be evaluated against a proper chronological holdout and should not replace athlete judgment or a qualified coach.

## Environment variables

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./gym.db` | SQLAlchemy connection URL |
| `LOG_LEVEL` | `INFO` | Python logging threshold |
| `MODEL_PATH` | `models/latest.joblib` | Model bundle path used by inference |

Copy `.env.example` to `.env` for local notes. The application loads `.env` locally through `python-dotenv`. Environment variables set by your shell or deployment platform take precedence. Never commit a real `.env` file or production credentials.

## Deployment

`render.yaml` is a starting Blueprint for a Docker web service and managed PostgreSQL database. Connect the repository in your hosting provider, verify the provider's current database pricing/availability, and set `DATABASE_URL` as a secret environment variable. After deployment, check `/health` and `/docs`. A public deployment and a working production database have **not** been provisioned by this repository package.

## Architecture decisions

- **Volume stored at write time:** graph aggregation is simple and fast; CRUD owns the source-of-truth formula.
- **Variant is a first-class field:** paused squats, high-bar squats, and other variations have separate progression histories.
- **Pure calculations:** graph logic is testable without HTTP or database dependencies and can be reused for ML features.
- **Pydantic at the boundary:** invalid input is rejected before business logic or persistence.
- **Environment-driven database:** the same application can use SQLite locally and PostgreSQL in deployment.
- **Model metadata travels with the artifact:** feature names, timestamp, MAE, and training means make predictions traceable.
- **No fabricated plan values:** family and variant granularities are kept distinct because the workbook does not provide full variant-level weekly plans.

## License

Add a license before accepting external contributions. Until then, all rights are reserved by the repository owner.
