from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.agents.bedrock_strands_agent import BedrockStrandsAgent
from src.config import AppConfig
from src.schemas.context import RunContext
from src.schemas.plan import AnalysisPlan, PlanStep
from src.tools.planner_tools import run_planner_python


class PlannerAgent(BedrockStrandsAgent):
    role_name = "planner"

    def __init__(self, config: AppConfig) -> None:
        super().__init__(
            config=config,
            prompt_path=config.planner_prompt_path,
            tools=[run_planner_python],
        )

    def plan(self, context: RunContext) -> AnalysisPlan:
        prompt_body = self.load_prompt().replace("{dataset_summary}", context.dataset_summary)

        if not self.is_enabled:
            raise RuntimeError(
                "PlannerAgent requires Bedrock/Strands for plan generation. "
                "Install and configure Bedrock/Strands."
            )

        payload = self.invoke_json(prompt_body)
        step_payloads = payload.get("steps", payload.get("items", []))
        return AnalysisPlan(
            objective=payload["objective"],
            steps=[self._build_step(index, item) for index, item in enumerate(step_payloads, start=1)],
            assumptions=list(payload.get("assumptions", [])),
        )

    def _build_step(self, default_step_id: int, payload: dict) -> PlanStep:
        return PlanStep(
            step_id=int(payload.get("step_id", default_step_id)),
            title=payload["title"],
            priority=payload["priority"],
            rationale=payload["rationale"],
            action=payload.get("action", ""),
            inputs=list(payload.get("inputs", [])),
            outputs=list(payload.get("outputs", [])),
            notes=payload.get("notes", ""),
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run PlannerAgent with planner.txt")
    parser.add_argument(
        "--data-dir",
        default="data/10002",
        help="Path to dataset folder",
    )
    parser.add_argument(
        "--date-from",
        default="2026-03-23",
        help="Start date in YYYY-MM-DD or YYYYMMDD",
    )
    parser.add_argument(
        "--date-to",
        default="2026-03-29",
        help="End date in YYYY-MM-DD or YYYYMMDD",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    config = AppConfig()
    planner = PlannerAgent(config)
    from src.utils.dataset_resolver import infer_building_id, resolve_dataset_files

    data_dir = Path(args.data_dir)
    selected_files = tuple(resolve_dataset_files(data_dir, args.date_from, args.date_to))
    context = RunContext(
        data_dir=data_dir,
        date_from=args.date_from,
        date_to=args.date_to,
        selected_files=selected_files,
        building_id=infer_building_id(data_dir, list(selected_files)),
    )
    plan = planner.plan(context)
    print(json.dumps(plan.to_dict(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
