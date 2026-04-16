from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.agents.bedrock_strands_agent import BedrockStrandsAgent
from src.config import AppConfig
from src.schemas.analysis import AnalysisResult
from src.schemas.context import RunContext
from src.schemas.evaluation import EvaluationResult
from src.schemas.plan import AnalysisPlan, PlanStep
from src.tools.analyzer_tools import (
    MANIFEST_PATH,
    run_analysis_python,
    run_data_processing_python,
    run_plot_python,
)


class AnalyzerAgent(BedrockStrandsAgent):
    role_name = "analyzer"

    def __init__(self, config: AppConfig) -> None:
        super().__init__(
            config=config,
            prompt_path=config.analyzer_prompt_path,
            tools=[run_data_processing_python, run_plot_python, run_analysis_python],
        )

    def analyze(
        self,
        context: RunContext,
        plan: AnalysisPlan | None,
        evaluation_feedback: EvaluationResult | None = None,
        retry_count: int = 0,
    ) -> AnalysisResult:
        prompt_body = self.load_prompt()
        prompt_body = prompt_body.replace("{dataset_summary}", context.dataset_summary)
        prompt_body = prompt_body.replace("{plan}", json.dumps(plan.to_dict() if plan else {}, ensure_ascii=False))
        prompt_body = prompt_body.replace(
            "{evaluation_feedback}",
            json.dumps(evaluation_feedback.to_dict() if evaluation_feedback else {}, ensure_ascii=False),
        )
        prompt_body = prompt_body.replace("{retry_count}", str(retry_count))

        if not self.is_enabled:
            raise RuntimeError(
                "AnalyzerAgent requires Bedrock/Strands for analysis generation. "
                "Install and configure Bedrock/Strands."
            )

        payload = self.invoke_json(prompt_body)
        return AnalysisResult(
            overall_summaries=list(payload.get("overall_summaries", [])),
            manifest_path=str(MANIFEST_PATH),
            raw_metrics=dict(payload.get("raw_metrics", {})),
            notes=list(payload.get("notes", [])),
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run AnalyzerAgent with analyzer.txt")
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
    parser.add_argument(
        "--plan-path",
        default="",
        help="Optional path to plan JSON file",
    )
    return parser


def load_plan(plan_path: str) -> AnalysisPlan | None:
    if not plan_path:
        return None
    payload = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    step_payloads = payload.get("steps", payload.get("items", []))
    return AnalysisPlan(
        objective=payload["objective"],
        steps=[
            PlanStep(
                step_id=int(item.get("step_id", index)),
                title=item["title"],
                priority=item["priority"],
                rationale=item["rationale"],
                action=item.get("action", ""),
                inputs=list(item.get("inputs", [])),
                outputs=list(item.get("outputs", [])),
                notes=item.get("notes", ""),
            )
            for index, item in enumerate(step_payloads, start=1)
        ],
        assumptions=payload.get("assumptions", []),
    )


def main() -> int:
    args = build_parser().parse_args()
    config = AppConfig()
    analyzer = AnalyzerAgent(config)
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
    plan = load_plan(args.plan_path)
    result = analyzer.analyze(context, plan)
    print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
