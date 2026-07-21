"""FastAPI entrypoint for the Microsoft Agent Framework demo application."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from agents import ReviewerAgent, WriterAgent
from api import router
from config.logging_config import configure_logging
from config.prompt_loader import PromptLoader
from config.settings import AppSettings, ConfigurationError


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = AppSettings.load()
    logger = configure_logging(settings.log_file)
    logger.info("Application startup initiated")

    prompt_loader = PromptLoader(settings.prompts_dir)
    writer_prompt = prompt_loader.load_system_prompt("writer.yaml")
    reviewer_prompt = prompt_loader.load_system_prompt("reviewer.yaml")

    app.state.logger = logger
    app.state.settings = settings
    app.state.writer_agent = WriterAgent(
        azure_settings=settings.azure_openai,
        system_prompt=writer_prompt,
    )
    app.state.reviewer_agent = ReviewerAgent(
        azure_settings=settings.azure_openai,
        system_prompt=reviewer_prompt,
    )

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
