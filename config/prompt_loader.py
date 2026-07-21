"""YAML-driven prompt loading and validation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


class PromptConfigurationError(RuntimeError):
    """Raised when prompt YAML files are missing or invalid."""


@dataclass(frozen=True)
class PromptSpec:
    """Structured prompt specification loaded from YAML."""

    agent_name: str
    role: str
    description: str
    system_prompt: str
    instructions: list[str]
    constraints: list[str]
    input_expectations: list[str]
    output_expectations: list[str]
    response_format: list[str]
    examples: list[dict[str, Any]]
    model_parameters: dict[str, Any]


class PromptLoader:
    """Reusable loader for agent prompt YAML files."""

    REQUIRED_TOP_LEVEL_KEYS = {
        "agent",
        "system_prompt",
        "instructions",
        "constraints",
        "input_expectations",
        "output_expectations",
        "response_format",
    }

    REQUIRED_AGENT_KEYS = {"name", "role", "description"}

    def __init__(self, prompts_dir: Path) -> None:
        self.prompts_dir = prompts_dir

    def load_system_prompt(self, file_name: str) -> str:
        """Load YAML and convert it into a structured system prompt string."""
        spec = self.load_spec(file_name)
        return self._build_system_prompt(spec)

    def load_spec(self, file_name: str) -> PromptSpec:
        """Load a prompt YAML file and return a validated PromptSpec."""
        file_path = self.prompts_dir / file_name

        if not file_path.exists():
            raise PromptConfigurationError(
                f"Prompt file not found: '{file_path}'."
            )

        try:
            raw = yaml.safe_load(file_path.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            raise PromptConfigurationError(
                f"Invalid YAML in '{file_path}': {exc}"
            ) from exc
        except OSError as exc:
            raise PromptConfigurationError(
                f"Unable to read prompt file '{file_path}': {exc}"
            ) from exc

        if not isinstance(raw, dict):
            raise PromptConfigurationError(
                f"Prompt file '{file_path}' must contain a YAML object at the root."
            )

        self._validate_required_keys(raw, file_path)

        agent_info = raw["agent"]
        return PromptSpec(
            agent_name=self._require_string(agent_info, "name", file_path),
            role=self._require_string(agent_info, "role", file_path),
            description=self._require_string(agent_info, "description", file_path),
            system_prompt=self._require_string(raw, "system_prompt", file_path),
            instructions=self._require_string_list(raw, "instructions", file_path),
            constraints=self._require_string_list(raw, "constraints", file_path),
            input_expectations=self._require_string_list(raw, "input_expectations", file_path),
            output_expectations=self._require_string_list(raw, "output_expectations", file_path),
            response_format=self._require_string_list(raw, "response_format", file_path),
            examples=self._optional_examples(raw.get("examples", []), file_path),
            model_parameters=self._optional_model_parameters(raw.get("model_parameters", {}), file_path),
        )

    def _validate_required_keys(self, raw: dict[str, Any], file_path: Path) -> None:
        missing = self.REQUIRED_TOP_LEVEL_KEYS.difference(raw.keys())
        if missing:
            keys = ", ".join(sorted(missing))
            raise PromptConfigurationError(
                f"Prompt file '{file_path}' is missing required fields: {keys}"
            )

        if not isinstance(raw["agent"], dict):
            raise PromptConfigurationError(
                f"Field 'agent' must be an object in '{file_path}'."
            )

        missing_agent = self.REQUIRED_AGENT_KEYS.difference(raw["agent"].keys())
        if missing_agent:
            keys = ", ".join(sorted(missing_agent))
            raise PromptConfigurationError(
                f"Field 'agent' in '{file_path}' is missing required fields: {keys}"
            )

    def _require_string(self, data: dict[str, Any], key: str, file_path: Path) -> str:
        value = data.get(key)
        if not isinstance(value, str) or not value.strip():
            raise PromptConfigurationError(
                f"Field '{key}' in '{file_path}' must be a non-empty string."
            )
        return value.strip()

    def _require_string_list(self, data: dict[str, Any], key: str, file_path: Path) -> list[str]:
        value = data.get(key)
        if not isinstance(value, list) or not value:
            raise PromptConfigurationError(
                f"Field '{key}' in '{file_path}' must be a non-empty list of strings."
            )

        cleaned: list[str] = []
        for item in value:
            if not isinstance(item, str) or not item.strip():
                raise PromptConfigurationError(
                    f"Field '{key}' in '{file_path}' must contain only non-empty strings."
                )
            cleaned.append(item.strip())
        return cleaned

    def _optional_examples(self, examples: Any, file_path: Path) -> list[dict[str, Any]]:
        if examples is None:
            return []
        if not isinstance(examples, list):
            raise PromptConfigurationError(
                f"Field 'examples' in '{file_path}' must be a list when provided."
            )
        for entry in examples:
            if not isinstance(entry, dict):
                raise PromptConfigurationError(
                    f"Each example in '{file_path}' must be an object."
                )
        return examples

    def _optional_model_parameters(self, model_parameters: Any, file_path: Path) -> dict[str, Any]:
        if model_parameters is None:
            return {}
        if not isinstance(model_parameters, dict):
            raise PromptConfigurationError(
                f"Field 'model_parameters' in '{file_path}' must be an object when provided."
            )
        return model_parameters

    def _build_system_prompt(self, spec: PromptSpec) -> str:
        lines: list[str] = [
            f"Agent Name: {spec.agent_name}",
            f"Role: {spec.role}",
            f"Description: {spec.description}",
            "",
            "System Prompt:",
            spec.system_prompt,
            "",
            "Instructions:",
            *[f"- {item}" for item in spec.instructions],
            "",
            "Constraints:",
            *[f"- {item}" for item in spec.constraints],
            "",
            "Input Expectations:",
            *[f"- {item}" for item in spec.input_expectations],
            "",
            "Output Expectations:",
            *[f"- {item}" for item in spec.output_expectations],
            "",
            "Response Format:",
            *[f"- {item}" for item in spec.response_format],
        ]

        if spec.examples:
            lines.append("")
            lines.append("Examples:")
            for index, example in enumerate(spec.examples, start=1):
                lines.append(f"- Example {index}:")
                for key, value in example.items():
                    lines.append(f"  {key}: {value}")

        if spec.model_parameters:
            lines.append("")
            lines.append("Model Parameters:")
            for key, value in spec.model_parameters.items():
                lines.append(f"- {key}: {value}")

        return "\n".join(lines).strip()
