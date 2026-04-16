from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from src.schemas.analysis import AnalysisResult
from src.schemas.context import RunContext
from src.schemas.evaluation import EvaluationResult
from src.schemas.plan import AnalysisPlan


@dataclass
class WorkflowState:
    context: RunContext
    plan: Optional[AnalysisPlan] = None
    analysis: Optional[AnalysisResult] = None
    evaluation: Optional[EvaluationResult] = None
    evaluation_history: list[EvaluationResult] = field(default_factory=list)
    report_html: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 1
    current_node: str = "idle"
    current_status: str = "pending"
    last_completed_node: str = ""
    next_node: str = "planner"
    history: list[str] = field(default_factory=list)
    node_events: list[str] = field(default_factory=list)
