"""Writer agent implementation."""

from __future__ import annotations

from dataclasses import dataclass

from agent_framework import Agent
from agent_framework.openai import OpenAIChatClient

from config.settings import AzureOpenAISettings


@dataclass
class WriterAgent:
    """Generates initial, detailed technical drafts from user prompts."""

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
            name="WriterAgent",
            description="Creates high-quality first drafts in Markdown.",
            client=self._client,
            instructions=self.system_prompt,
        )

    async def run(self, user_prompt: str) -> str:
        """Generate a draft response from the writer agent."""
        return await self._agent.run(user_prompt)
