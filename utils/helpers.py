"""Shared helper functions for console UX and agent results."""

from __future__ import annotations

from datetime import timedelta
from typing import Any


def ensure_non_empty_prompt(value: str) -> str:
    """Validate and normalize a user prompt."""
    prompt = value.strip()
    if not prompt:
        raise ValueError("User prompt cannot be empty.")
    return prompt


def extract_agent_text(result: Any) -> str:
    """Extract response text from different Agent Framework result shapes."""
    if result is None:
        return ""

    # Most common shape for agent-framework is a string representation.
    if isinstance(result, str):
        return result.strip()

    text = getattr(result, "text", None)
    if isinstance(text, str) and text.strip():
        return text.strip()

    messages = getattr(result, "messages", None)
    if isinstance(messages, list) and messages:
        first = messages[0]
        candidate = getattr(first, "text", None)
        if isinstance(candidate, str) and candidate.strip():
            return candidate.strip()

    return str(result).strip()


def format_elapsed(seconds: float) -> str:
    """Format elapsed time into a readable duration."""
    return str(timedelta(seconds=round(seconds, 3)))


def banner(title: str) -> str:
    """Create a terminal banner section."""
    line = "-" * 51
    return f"{line}\n{title}\n{line}"
