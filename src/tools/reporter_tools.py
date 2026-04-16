from __future__ import annotations

import json
import re
from pathlib import Path

from strands import tool

from src.schemas.analysis import AnalysisResult
from src.tools.evaluator_tools import get_artifact_metadata
from src.tools.run_python import run_python


@tool
def run_reporter_python(code: str) -> str:
    """
    Run short Python code for report preparation.

    Use this tool only to inspect saved artifacts and extract the minimum evidence
    needed for the final HTML report, for example:
    - read manifest.json
    - inspect saved csv/txt artifact files
    - extract small snippets or summary values for the report

    Restrictions:
    - Do not modify datasets, artifacts, or source files.
    - Do not rerun the analysis workflow.
    - Do not open or print plot HTML artifact contents. Use only their path/metadata.
    - Keep output concise and focused on report construction.

    Args:
        code: Python code that prints the needed report context.

    Returns:
        Captured stdout from the executed code.
    """

    return run_python(code)


def save_html(report_dir: Path, content: str) -> Path:
    report_dir.mkdir(parents=True, exist_ok=True)
    path = report_dir / "report.html"
    path.write_text(_inline_plot_artifacts(content), encoding="utf-8")
    return path


def save_analysis(report_dir: Path, analysis: AnalysisResult) -> Path:
    report_dir.mkdir(parents=True, exist_ok=True)
    path = report_dir / "analysis.json"
    path.write_text(
        json.dumps(analysis.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return path


def _inline_plot_artifacts(content: str) -> str:
    pattern = re.compile(r"<div data-plot-html=['\"]([^'\"]+)['\"]></div>")

    def replace(match: re.Match[str]) -> str:
        artifact_path = Path(match.group(1))
        if not artifact_path.exists():
            return f"<p>Plot artifact not found: {artifact_path}</p>"

        artifact_html = artifact_path.read_text(encoding="utf-8")
        body_match = re.search(r"<body[^>]*>(.*)</body>", artifact_html, flags=re.DOTALL | re.IGNORECASE)
        if body_match:
            return body_match.group(1).strip()
        return artifact_html

    return pattern.sub(replace, content)
