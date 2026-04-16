from __future__ import annotations

import json
from pathlib import Path

from strands import tool

from src.tools.run_python import run_python


@tool
def get_artifact_metadata(manifest_path: str) -> str:
    """
    Load analyzer artifact manifest metadata for evaluation.

    Use this tool when you need to inspect what artifacts were produced by the analyzer
    without reading the raw dataset again.

    Args:
        manifest_path: Path to manifest.json.

    Returns:
        JSON string containing a compact manifest summary for evaluation.
    """

    path = Path(manifest_path)
    if not path.exists():
        raise FileNotFoundError(f"Manifest not found: {manifest_path}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    artifacts = payload.get("artifacts", [])

    latest_by_artifact_id: dict[str, dict] = {}
    for artifact in artifacts:
        artifact_id = str(artifact.get("artifact_id", ""))
        if artifact_id:
            latest_by_artifact_id[artifact_id] = artifact

    compact_latest = []
    for artifact in latest_by_artifact_id.values():
        compact_latest.append(
            {
                "step_id": artifact.get("step_id"),
                "artifact_id": artifact.get("artifact_id"),
                "artifact_type": artifact.get("artifact_type"),
                "artifact_path": artifact.get("artifact_path"),
                "summary": artifact.get("summary"),
                "metadata": artifact.get("metadata", {}),
                "preview_head": list(artifact.get("preview", []))[:2],
            }
        )

    compact_payload = {
        "dataset_path": payload.get("dataset_path", ""),
        "artifact_count": len(artifacts),
        "latest_artifacts": compact_latest,
    }
    return json.dumps(compact_payload, ensure_ascii=False)


@tool
def run_evaluator_python(code: str) -> str:
    """
    Run short Python code for evaluation and verification.

    Use this tool only to inspect analyzer outputs during evaluation, for example:
    - read `manifest.json`
    - open saved csv/txt/html artifact files
    - check whether summaries match file contents
    - inspect a few rows or aggregate values for confirmation

    Restrictions:
    - Do not modify datasets, artifacts, or source files.
    - Do not run a new analysis workflow.
    - Keep output concise and print only the evidence needed for evaluation.

    Args:
        code: Python code that prints the verification result.

    Returns:
        Captured stdout from the executed code.
    """

    return run_python(code)
