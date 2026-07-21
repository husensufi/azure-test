"""Pydantic models for the Microsoft Agent Framework FastAPI application."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Request schema for the chat endpoint."""

    message: str = Field(
        ..., min_length=1, description="User prompt text for the agent workflow"
    )


class ChatResponse(BaseModel):
    """Response schema for the chat endpoint."""

    response: str = Field(..., description="Acknowledgement message for queued processing")
