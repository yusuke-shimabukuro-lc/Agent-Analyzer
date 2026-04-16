from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
from typing import Any, Iterable, Optional

from src.config import AppConfig

try:
    from strands import Agent
    from strands.models.bedrock import BedrockModel
except ImportError:  # pragma: no cover - only exercised when strands is installed
    Agent = None
    BedrockModel = None


class BedrockStrandsAgent:
    role_name = "base"

    def __init__(self, config: AppConfig, prompt_path: Path, tools: Optional[Iterable[Any]] = None) -> None:
        self.config = config
        self.prompt_path = prompt_path
        self.tools = list(tools or [])

    @property
    def is_enabled(self) -> bool:
        return Agent is not None and BedrockModel is not None

    def load_prompt(self) -> str:
        return self.prompt_path.read_text(encoding="utf-8").strip()

    def invoke_text(self, user_input: str) -> str:
        if not self.is_enabled:
            raise RuntimeError(
                "Bedrock Strands agent is not available. "
                "Install strands-agents and its Bedrock dependencies."
            )

        model = BedrockModel(
            model_id=self.config.bedrock_model_id,
            region_name=self.config.aws_region,
            temperature=self.config.bedrock_temperature,
            max_tokens=self.config.bedrock_max_tokens,
        )
        agent = Agent(
            model=model,
            tools=self.tools,
            system_prompt=self.load_prompt(),
        )
        captured_stdout = io.StringIO()
        with contextlib.redirect_stdout(captured_stdout):
            response = agent(user_input)
        return str(response)

    def invoke_json(self, user_input: str) -> dict[str, Any]:
        raw = self.invoke_text(user_input)
        return self._extract_json_object(raw)

    def _extract_json_object(self, raw: str) -> dict[str, Any]:
        start = raw.find("{")
        end = raw.rfind("}")
        if start == -1 or end == -1 or end < start:
            raise ValueError(f"{self.role_name} agent response did not contain a JSON object")
        return json.loads(raw[start : end + 1])
