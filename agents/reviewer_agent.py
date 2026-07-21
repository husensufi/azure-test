"""Reviewer agent implementation."""

from __future__ import annotations

from dataclasses import dataclass

from agent_framework import Agent
from agent_framework.openai import OpenAIChatClient

from config.settings import AzureOpenAISettings


@dataclass
class ReviewerAgent:
    """Reviews and improves writer drafts while preserving intent."""

    azure_settings: AzureOpenAISettings
    system_prompt: str

    def __post_init__(self) -> None:
        self._client = OpenAIChatClient(
            api_key=self.azure_settings.api_key,
            azure_endpoint=self.azure_settings.endpoint,
            model=self.azure_settings.deployment_name,
            api_version=self.azure_settings.api_version,
        )
        self._agent = Agent(
            name="ReviewerAgent",
            description="Improves grammar, clarity, and technical quality.",
            client=self._client,
            instructions=self.system_prompt,
        )

    async def run(self, writer_output: str) -> str:
        """Review and improve only the writer output."""
        review_request = (
            "Review and improve the following Markdown draft. "
            "Return only the improved Markdown output:\n\n"
            f"{writer_output}"
        )
        return await self._agent.run(review_request)
