"""FastAPI application entrypoint for AI Marketing Command Center."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.agents.employees import seed_permanent_employees
from app.agents.registry import ensure_agent_skill_files
from app.api.routes import router as api_router
from app.db.database import init_db
from app.db.zeus_loader import ensure_zeus_workspace

FRONTEND_DIR = Path(__file__).resolve().parent / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    ensure_zeus_workspace()
    seed_permanent_employees()
    ensure_agent_skill_files()
    yield


app = FastAPI(
    title="AI Marketing Command Center",
    description="Enterprise Multi-Agent AI Marketing & Business Development Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(api_router)

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/")
def serve_index():
    index_file = FRONTEND_DIR / "index.html"
    return FileResponse(str(index_file))
