"""FastAPI application entry point."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates

import app.models  # noqa: F401 - register ORM tables before create_all
from app.database import Base, engine
from app.logging_config import setup_logging
from app.routers import graphs, ml, sessions, users

logger = setup_logging()
templates = Jinja2Templates(directory="app/templates")


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Create missing tables for the starter deployment.

    For production schema changes, replace create_all with Alembic migrations.
    """
    if not getattr(_app.state, "skip_create_tables", False):
        Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Gym Progress Dashboard",
    description=(
        "A multi-user strength-training tracker with analytics and a baseline "
        "MLOps workflow. See README for data-scope notes."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(users.router)
app.include_router(sessions.router)
app.include_router(graphs.router)
app.include_router(ml.router)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def dashboard(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={"default_user_id": 1},
    )


@app.exception_handler(Exception)
async def unhandled_exception(request: Request, exc: Exception) -> JSONResponse:
    logger.error(
        "unhandled_exception method=%s path=%s",
        request.method,
        request.url.path,
        exc_info=(type(exc), exc, exc.__traceback__),
    )
    return JSONResponse(status_code=500, content={"detail": "internal error"})
