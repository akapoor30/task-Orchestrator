"""FastAPI application — entry point for the Task Orchestration System."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.database import init_db

STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown hooks."""
    # Create database tables
    await init_db()
    yield


app = FastAPI(
    title="Task Orchestration System",
    description="LLM-powered task extraction, prioritization, and execution pipeline",
    version="0.1.0",
    lifespan=lifespan,
)

# ── Middleware ─────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── API Routers ────────────────────────────────────────────
from app.routers import health, tasks, workflows  # noqa: E402

app.include_router(workflows.router)
app.include_router(tasks.router)
app.include_router(health.router)

# ── Static files & SPA ────────────────────────────────────
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
async def serve_dashboard():
    """Serve the single-page dashboard."""
    return FileResponse(str(STATIC_DIR / "index.html"))
