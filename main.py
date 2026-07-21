"""FastAPI entrypoint for the Microsoft Agent Framework demo application."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from api import router
from config.logging_config import configure_logging
from config.settings import AppSettings


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = AppSettings.load()
    logger = configure_logging(settings.log_file)
    logger.info("Application startup initiated")

    app.state.logger = logger
    app.state.settings = settings
    app.state.service_bus_publisher = None

    logger.info("Application startup completed")

    try:
        yield
    finally:
        logger.info("Application shutdown completed")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="Microsoft Agent Framework Demo",
        version="1.0.0",
        description="A FastAPI wrapper for the existing terminal-based Microsoft Agent Framework application.",
        lifespan=lifespan,
    )

    app.include_router(router)
    return app


app = create_app()


@app.get("/ready", response_class=JSONResponse)
async def ready() -> JSONResponse:
    """Readiness endpoint used by container platforms."""
    return JSONResponse({"status": "healthy"})


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info",
    )
