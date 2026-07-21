"""FastAPI router for the Microsoft Agent Framework application."""

from __future__ import annotations

import logging
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from openai import APIConnectionError, APIError, APITimeoutError, AuthenticationError

from models import ChatRequest, ChatResponse
from utils.helpers import ensure_non_empty_prompt, extract_agent_text
from agent_framework.exceptions import AgentException, AgentFrameworkException, ChatClientException


router = APIRouter()


@router.get("/", response_class=JSONResponse)
async def root() -> JSONResponse:
    """Application root endpoint for health checks."""
    return JSONResponse({"status": "healthy", "application": "Microsoft Agent Framework Demo"})


@router.get("/health", response_class=JSONResponse)
async def health() -> JSONResponse:
    """Basic health endpoint used by Azure Container Apps."""
    return JSONResponse({"status": "healthy"})


@router.post("/chat", response_model=ChatResponse)
async def chat(request: Request, payload: ChatRequest) -> ChatResponse:
    """Process a chat request through the writer and reviewer agents."""
    logger = getattr(request.app.state, "logger", logging.getLogger("multi_agent_app.api"))
    writer = getattr(request.app.state, "writer_agent", None)
    reviewer = getattr(request.app.state, "reviewer_agent", None)

    if writer is None or reviewer is None:
        logger.error("Agent instances are not initialized.")
        raise HTTPException(status_code=500, detail="Application is not ready.")

    try:
        user_prompt = ensure_non_empty_prompt(payload.message)
        logger.info("Chat request received")

        logger.info("Writer agent started")
        writer_result = await writer.run(user_prompt)
        writer_output = extract_agent_text(writer_result)
        logger.info("Writer agent completed")

        logger.info("Reviewer agent started")
        reviewer_result = await reviewer.run(writer_output)
        reviewed_output = extract_agent_text(reviewer_result)
        logger.info("Reviewer agent completed")

        return ChatResponse(response=reviewed_output)

    except ValueError as exc:
        logger.warning("Validation error processing chat request: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc))
    except (AuthenticationError, APITimeoutError, APIConnectionError, APIError) as exc:
        logger.error("Azure OpenAI error: %s", exc)
        raise HTTPException(status_code=502, detail="Azure OpenAI service error.")
    except (AgentException, AgentFrameworkException, ChatClientException) as exc:
        logger.error("Agent framework processing error: %s", exc)
        raise HTTPException(status_code=502, detail="Agent framework error.")
    except Exception as exc:  # pragma: no cover
        logger.exception("Unexpected error in chat endpoint")
        raise HTTPException(status_code=500, detail="Unexpected server error.")
