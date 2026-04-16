from __future__ import annotations

import html
import json
from pathlib import Path

from src.agents.bedrock_strands_agent import BedrockStrandsAgent
from src.config import AppConfig
from src.schemas.analysis import AnalysisResult
from src.schemas.context import RunContext
from src.schemas.plan import AnalysisPlan
from src.tools.reporter_tools import get_artifact_metadata, run_reporter_python


class ReporterAgent(BedrockStrandsAgent):
    role_name = "reporter"

    def __init__(self, config: AppConfig) -> None:
        super().__init__(
            config=config,
            prompt_path=config.reporter_prompt_path,
            tools=[get_artifact_metadata, run_reporter_python],
        )

    def render(
        self,
        context: RunContext,
        plan: AnalysisPlan | None,
        analysis: AnalysisResult,
    ) -> str:
        prompt_body = self.load_prompt()
        prompt_body = prompt_body.replace(
            "{plan}",
            json.dumps(plan.to_dict() if plan else {}, ensure_ascii=False),
        )
        prompt_body = prompt_body.replace(
            "{analysis}",
            json.dumps(analysis.to_dict(), ensure_ascii=False),
        )
        prompt_body = prompt_body.replace("{dataset_summary}", context.dataset_summary)
        report_html = self.invoke_text(prompt_body)
        return self._inject_artifact_section(report_html, analysis.manifest_path)

    def _build_artifact_section(self, manifest_path: str) -> str:
        if not manifest_path:
            return ""

        path = Path(manifest_path)
        if not path.exists():
            return ""

        payload = json.loads(path.read_text(encoding="utf-8"))
        artifacts = payload.get("artifacts", [])
        latest_by_id: dict[str, dict] = {}
        for artifact in artifacts:
            artifact_id = str(artifact.get("artifact_id", ""))
            if artifact_id:
                latest_by_id[artifact_id] = artifact

        plot_markup = ""
        for artifact in latest_by_id.values():
            artifact_path = str(artifact.get("artifact_path", ""))
            artifact_type = str(artifact.get("artifact_type", ""))
            if not plot_markup and artifact_type == "html" and Path(artifact_path).exists():
                plot_markup = (
                    "<section><h2>Plot</h2><div class='artifact-frame'>"
                    f"<div data-plot-html='{html.escape(artifact_path)}'></div>"
                    "</div></section>"
                )

        return plot_markup

    def _inject_artifact_section(self, report_html: str, manifest_path: str) -> str:
        artifact_section = self._build_artifact_section(manifest_path)
        if "</main>" in report_html:
            return report_html.replace("</main>", artifact_section + "\n  </main>", 1)
        if "</body>" in report_html:
            return report_html.replace("</body>", artifact_section + "\n</body>", 1)
        return report_html + "\n" + artifact_section
