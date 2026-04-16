from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

from src.agents.analyzer import AnalyzerAgent
from src.agents.evaluator import EvaluatorAgent
from src.agents.planner import PlannerAgent
from src.agents.reporter import ReporterAgent
from src.config import AppConfig
from src.schemas.context import RunContext
from src.schemas.output import RunArtifacts
from src.schemas.workflow_state import WorkflowState
from src.tools.reporter_tools import save_analysis, save_html


class MultiAgentRunner:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.planner = PlannerAgent(config)
        self.analyzer = AnalyzerAgent(config)
        self.evaluator = EvaluatorAgent(config)
        self.reporter = ReporterAgent(config)

    def run(
        self,
        context: RunContext,
        progress_callback: Callable[[WorkflowState], None] | None = None,
    ) -> RunArtifacts:
        state = WorkflowState(context=context)

        while state.next_node != "end":
            state = self._run_next_node(state, progress_callback)

        if state.analysis is None or state.report_html is None:
            raise RuntimeError("Workflow finished without analysis/report output")

        analysis_path = save_analysis(self.config.report_dir, state.analysis)
        report_path = save_html(self.config.report_dir, state.report_html)
        return RunArtifacts(analysis_path=analysis_path, report_path=report_path)

    def _run_next_node(
        self,
        state: WorkflowState,
        progress_callback: Callable[[WorkflowState], None] | None,
    ) -> WorkflowState:
        node_name = state.next_node
        running_state = replace(
            state,
            current_node=node_name,
            current_status="running",
            node_events=[*state.node_events, f"start:{node_name}"],
        )
        if progress_callback is not None:
            progress_callback(running_state)

        if node_name == "planner":
            plan = self.planner.plan(running_state.context)
            next_state = replace(
                running_state,
                plan=plan,
                next_node="analyzer",
                history=[*running_state.history, "planner"],
            )
        elif node_name == "analyzer":
            analysis = self.analyzer.analyze(
                running_state.context,
                running_state.plan,
                evaluation_feedback=running_state.evaluation,
                retry_count=running_state.retry_count,
            )
            if running_state.evaluation and running_state.evaluation.followup_tasks:
                analysis.notes.append(
                    "Evaluator差し戻し対応: " + " / ".join(running_state.evaluation.followup_tasks)
                )
            next_state = replace(
                running_state,
                analysis=analysis,
                next_node="evaluator",
                history=[*running_state.history, "analyzer"],
            )
        elif node_name == "evaluator":
            if running_state.analysis is None:
                raise RuntimeError("Analyzer output is required before evaluation")

            evaluation = self.evaluator.evaluate(running_state.plan, running_state.analysis)
            evaluation_history = [*running_state.evaluation_history, evaluation]
            history = [*running_state.history, "evaluator"]

            if evaluation.verdict == "sufficient":
                next_state = replace(
                    running_state,
                    evaluation=evaluation,
                    evaluation_history=evaluation_history,
                    next_node="reporter",
                    history=history,
                )
            elif running_state.retry_count < running_state.max_retries:
                next_state = replace(
                    running_state,
                    evaluation=evaluation,
                    evaluation_history=evaluation_history,
                    retry_count=running_state.retry_count + 1,
                    next_node="analyzer",
                    history=history,
                )
            else:
                running_state.analysis.notes.append("Evaluator基準を満たさないまま最大リトライ回数に到達")
                next_state = replace(
                    running_state,
                    evaluation=evaluation,
                    evaluation_history=evaluation_history,
                    next_node="reporter",
                    history=history,
                )
        elif node_name == "reporter":
            if running_state.analysis is None:
                raise RuntimeError("Analysis is required before reporting")

            report = self.reporter.render(running_state.context, running_state.plan, running_state.analysis)
            next_state = replace(
                running_state,
                report_html=report,
                next_node="end",
                history=[*running_state.history, "reporter"],
            )
        else:
            raise ValueError(f"Unknown node: {node_name}")

        completed_state = replace(
            next_state,
            current_node=node_name,
            current_status="completed",
            last_completed_node=node_name,
            node_events=[*next_state.node_events, f"done:{node_name}"],
        )
        if progress_callback is not None:
            progress_callback(completed_state)

        return completed_state
