from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
REPORT_DIR = PROJECT_ROOT / "reports" / "generated"
PROMPT_DIR = PROJECT_ROOT / "src" / "prompts"

load_dotenv(PROJECT_ROOT / ".env")


def _get_env_with_aliases(*names: str, default: str) -> str:
    for name in names:
        value = os.getenv(name)
        if value not in (None, ""):
            return value
    return default


@dataclass(frozen=True)
class AppConfig:
    report_dir: Path = REPORT_DIR
    planner_prompt_path: Path = PROMPT_DIR / "planner.txt"
    analyzer_prompt_path: Path = PROMPT_DIR / "analyzer.txt"
    evaluator_prompt_path: Path = PROMPT_DIR / "evaluator.txt"
    reporter_prompt_path: Path = PROMPT_DIR / "reporter.txt"
    aws_region: str = os.getenv("AWS_REGION", "ap-northeast-1")
    bedrock_model_id: str = os.getenv(
        "BEDROCK_MODEL_ID",
        "apac.anthropic.claude-sonnet-4-20250514-v1:0",
    )
    bedrock_temperature: float = float(os.getenv("BEDROCK_TEMPERATURE", "0"))
    bedrock_max_tokens: int = int(
        _get_env_with_aliases(
            "BEDROCK_MAX_TOKENS",
            "MAX_TOKENS",
            "MAX_TOKEN",
            default="4000",
        )
    )
