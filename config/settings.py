"""Application settings management."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class ServiceBusSettings:
    """Azure Service Bus configuration loaded from environment variables."""

    connection_string: str
    queue_name: str


class ConfigurationError(RuntimeError):
    """Raised when required configuration is missing or invalid."""


@dataclass(frozen=True)
class AzureOpenAISettings:
    """Azure OpenAI configuration loaded from environment variables."""

    endpoint: str
    api_key: str
    deployment_name: str
    api_version: str


@dataclass(frozen=True)
class AppSettings:
    """Top-level immutable application settings."""

    root_dir: Path
    logs_dir: Path
    prompts_dir: Path
    log_file: Path
    azure_openai: AzureOpenAISettings
    service_bus: ServiceBusSettings

    @classmethod
    def load(cls, env_file: Path | None = None) -> "AppSettings":
        """Load and validate settings from environment variables and optional .env file."""
        root_dir = Path(__file__).resolve().parents[1]
        env_candidates: list[Path] = []

        if env_file is not None:
            env_candidates.append(env_file)

        env_candidates.extend(
            [
                root_dir / ".env",
                Path.cwd() / ".env",
            ]
        )

        for candidate in dict.fromkeys(env_candidates):
            if candidate.exists():
                load_dotenv(dotenv_path=candidate, override=False)

        endpoint = cls._require_env("AZURE_OPENAI_ENDPOINT")
        api_key = cls._require_env("AZURE_OPENAI_API_KEY")
        deployment_name = cls._require_env("AZURE_OPENAI_CHAT_DEPLOYMENT_NAME")
        api_version = cls._require_env("AZURE_OPENAI_API_VERSION")
        service_bus_connection_string = cls._require_env("SERVICE_BUS_CONNECTION_STRING")
        service_bus_queue_name = cls._require_env("SERVICE_BUS_QUEUE_NAME")

        logs_dir = root_dir / "logs"
        prompts_dir = root_dir / "prompts"
        logs_dir.mkdir(parents=True, exist_ok=True)

        return cls(
            root_dir=root_dir,
            logs_dir=logs_dir,
            prompts_dir=prompts_dir,
            log_file=logs_dir / "app.log",
            azure_openai=AzureOpenAISettings(
                endpoint=endpoint,
                api_key=api_key,
                deployment_name=deployment_name,
                api_version=api_version,
            ),
            service_bus=ServiceBusSettings(
                connection_string=service_bus_connection_string,
                queue_name=service_bus_queue_name,
            ),
        )

    @staticmethod
    def _require_env(name: str) -> str:
        value = os.getenv(name, "").strip()
        if not value:
            raise ConfigurationError(f"Missing required environment variable: {name}")
        return value
