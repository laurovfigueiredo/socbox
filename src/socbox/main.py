"""
SOCBox - Unified Security Operations Center Platform
Main FastAPI Application
"""

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .config import settings
from .database import init_db
from .log_ingestion import LogIngestionEngine
from .api import logs, alerts, rules, stats, health

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("socbox")

ingestion_engine: LogIngestionEngine | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global ingestion_engine
    logger.info("🚀 SOCBox starting up...")
    await init_db()
    ingestion_engine = LogIngestionEngine()
    asyncio.create_task(ingestion_engine.start())
    logger.info("✅ SOCBox is ready!")
    yield
    logger.info("🛑 SOCBox shutting down...")
    if ingestion_engine:
        await ingestion_engine.stop()


app = FastAPI(
    title="SOCBox",
    description="Unified Security Operations Center Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Routes
app.include_router(health.router, prefix="/api/v1", tags=["health"])
app.include_router(logs.router, prefix="/api/v1", tags=["logs"])
app.include_router(alerts.router, prefix="/api/v1", tags=["alerts"])
app.include_router(rules.router, prefix="/api/v1", tags=["rules"])
app.include_router(stats.router, prefix="/api/v1", tags=["stats"])

# Grafana SimpleJSON datasource endpoints
from .api import grafana
app.include_router(grafana.router, prefix="/grafana", tags=["grafana"])

# Static files & templates
web_dir = Path(settings.WEB_DIR)
if web_dir.exists():
    app.mount("/static", StaticFiles(directory=str(web_dir / "static")), name="static")
    templates = Jinja2Templates(directory=str(web_dir / "templates"))

    @app.get("/")
    async def index(request: Request):
        return templates.TemplateResponse("index.html", {"request": request})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "socbox.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )
