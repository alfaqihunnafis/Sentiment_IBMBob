"""
main.py
-------
FastAPI application factory.

Responsibilities:
  - Create and configure the FastAPI instance.
  - Register all routers.
  - Configure structured logging (PRD § 6 – Observability).
  - Expose liveness and readiness probes for container orchestration.
"""

import logging
import logging.config

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app.config import settings
from app.routers import feedback

# ---------------------------------------------------------------------------
# Logging configuration
# ---------------------------------------------------------------------------
logging.config.dictConfig({
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json_like": {
            "format": (
                '{"time": "%(asctime)s", "level": "%(levelname)s", '
                '"module": "%(name)s", "message": "%(message)s"}'
            ),
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "json_like",
        },
    },
    "root": {
        "level": settings.LOG_LEVEL,
        "handlers": ["console"],
    },
})

# ---------------------------------------------------------------------------
# FastAPI application
# ---------------------------------------------------------------------------
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "SentiBob – Customer Feedback Sentiment Analyzer. "
        "Powered by IBM Bob LLM with 4-Layer Prompt Architecture."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
)

# ---------------------------------------------------------------------------
# CORS  (tighten origins list before going to production)
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.DEBUG else [],
    allow_credentials=False,
    allow_methods=["POST", "GET"],
    allow_headers=["Content-Type", "Authorization"],
)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------
app.include_router(feedback.router)


# ---------------------------------------------------------------------------
# Root redirect  (convenience — browser hits / and lands on interactive docs)
# ---------------------------------------------------------------------------
@app.get("/", include_in_schema=False)
async def root() -> RedirectResponse:
    return RedirectResponse(url="/docs")


# ---------------------------------------------------------------------------
# Health probes  (Kubernetes liveness / readiness)
# ---------------------------------------------------------------------------
@app.get("/healthz", tags=["Health"], summary="Liveness probe")
async def healthz() -> dict:
    return {"status": "alive", "version": settings.APP_VERSION}


@app.get("/readyz", tags=["Health"], summary="Readiness probe")
async def readyz() -> dict:
    # In production: check DB connection, queue connectivity, etc.
    return {"status": "ready", "version": settings.APP_VERSION}
