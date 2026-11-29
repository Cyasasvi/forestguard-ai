"""
app/main.py  –  ForestGuard AI  –  FastAPI application entry point
"""
from __future__ import annotations
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import init_db
from .ml_models import load_models
from .routes import router

logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s  [%(levelname)s]  %(name)s – %(message)s",
)
log = logging.getLogger("forestguard")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle."""
    log.info("ForestGuard AI starting up …")
    await init_db(settings.MONGO_URL, settings.MONGO_DB)
    load_models()
    log.info("Startup complete ✓")
    yield
    log.info("ForestGuard AI shutting down …")


app = FastAPI(
    title="ForestGuard AI",
    description="Satellite-based forest monitoring, deforestation detection, and fire-risk prediction.",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
origins = [o.strip() for o in settings.CORS_ORIGINS.split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
