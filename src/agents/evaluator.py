from __future__ import annotations

from src.agents.bedrock_strands_agent import BedrockStrandsAgent
from src.config import AppConfig
from src.schemas.analysis import AnalysisResult
from src.schemas.evaluation import EvaluationResult
from src.schemas.plan import AnalysisPlan
from src.tools.evaluator_tools import get_artifact_metadata, run_evaluator_python


class EvaluatorAgent(BedrockStrandsAgent):
    role_name = "evaluator"

    def __init__(self, config: AppConfig) -> None:
        super().__init__(
            config=config,
            prompt_path=config.evaluator_prompt_path,
            tools=[get_artifact_metadata, run_evaluator_python],
        )

    def evaluate(self, plan: AnalysisPlan | None, analysis: AnalysisResult) -> EvaluationResult:
        prompt_body = self.load_prompt()
        prompt_body = prompt_body.replace(
            "{plan}",
            str(plan.to_dict() if plan else {}),
        )
        prompt_body = prompt_body.replace("{analysis}", str(analysis.to_dict()))
        payload = self.invoke_json(prompt_body)
        return EvaluationResult(
            verdict=payload["verdict"],
            reasons=list(payload.get("reasons", [])),
            followup_tasks=list(payload.get("followup_tasks", [])),
            failed_step_ids=[int(step_id) for step_id in payload.get("failed_step_ids", [])],
        )
