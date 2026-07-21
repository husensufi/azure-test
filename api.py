"""FastAPI router for the Microsoft Agent Framework application."""

from __future__ import annotations

import logging
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from models import ChatRequest, ChatResponse
from utils.helpers import ensure_non_empty_prompt
from utils.servicebus_publisher import ServiceBusPublisher


router = APIRouter()


@router.get("/", response_class=JSONResponse)
async def root() -> JSONResponse:
    """Application root endpoint for health checks."""
    return JSONResponse({"status": "healthy", "application": "Microsoft Agent Framework Demo"})


@router.get("/health", response_class=JSONResponse)
async def health() -> JSONResponse:
    """Basic health endpoint used by Azure Container Apps."""
    return JSONResponse({"status": "healthy"})


@router.post("/chat", response_model=ChatResponse, status_code=202)
async def chat(request: Request, payload: ChatRequest) -> ChatResponse:
    """Publish a chat request to Azure Service Bus and return immediately."""
    logger = getattr(request.app.state, "logger", logging.getLogger("multi_agent_app.api"))
    settings = getattr(request.app.state, "settings", None)

    if settings is None:
        logger.error("Application settings are not initialized.")
        raise HTTPException(status_code=500, detail="Application is not ready.")

    try:
        user_prompt = ensure_non_empty_prompt(payload.message)
        logger.info("Chat request received for queue publishing")

        publisher = getattr(request.app.state, "service_bus_publisher", None)
        if publisher is None:
            publisher = ServiceBusPublisher(
                connection_string=settings.service_bus.connection_string,
                queue_name=settings.service_bus.queue_name,
                logger=logger,
            )
            request.app.state.service_bus_publisher = publisher

        published_message = await publisher.publish_message({"message": user_prompt})
        logger.info("Chat request accepted for asynchronous processing with caseId '%s'", published_message["caseId"])

        return ChatResponse(response="Request accepted for processing.")

    except ValueError as exc:
        logger.warning("Validation error processing chat request: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc))
    except RuntimeError as exc:
        logger.error("Service Bus publishing error: %s", exc)
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except Exception as exc:  # pragma: no cover
        logger.exception("Unexpected error in chat endpoint")
        raise HTTPException(status_code=500, detail="Unexpected server error.")
