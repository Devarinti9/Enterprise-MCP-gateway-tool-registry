from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import router
from app.db import Base, SessionLocal, engine
from app.services.observability import configure_tracing, instrument_fastapi
from app.services.tool_registry import seed_builtin_tools


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_builtin_tools(db)
    configure_tracing()
    yield


app = FastAPI(
    title="Enterprise MCP Gateway and AI Tool Registry",
    description="Secure tool registry and execution gateway for AI-agent integrations.",
    version="1.0.0",
    lifespan=lifespan,
)
app.include_router(router)
instrument_fastapi(app)
