from __future__ import annotations

import contextlib
import csv
import io
import json
from datetime import datetime
from pathlib import Path

from strands import tool

from src.config import PROJECT_ROOT
from src.schemas.artifact import AnalysisRunManifest, ArtifactRecord


ANALYZER_ARTIFACT_DIR = PROJECT_ROOT / "reports" / "generated" / "analyzer_artifacts"
MANIFEST_PATH = ANALYZER_ARTIFACT_DIR / "manifest.json"


def _artifact_path(output_name: str, suffix: str) -> Path:
    ANALYZER_ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = "".join(char if char.isalnum() or char in {"-", "_"} else "_" for char in output_name)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return ANALYZER_ARTIFACT_DIR / f"{timestamp}_{safe_name}{suffix}"


def _exec_code(code: str) -> tuple[dict[str, object], str]:
    globals_dict: dict[str, object] = {}
    stdout = io.StringIO()
    with contextlib.redirect_stdout(stdout):
        exec(code, globals_dict, globals_dict)
    return globals_dict, stdout.getvalue().strip()


def _load_manifest() -> AnalysisRunManifest:
    ANALYZER_ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    if not MANIFEST_PATH.exists():
        return AnalysisRunManifest(dataset_path="", selected_files=[])

    payload = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return AnalysisRunManifest(
        dataset_path=payload.get("dataset_path", ""),
        selected_files=list(payload.get("selected_files", [])),
        artifacts=[
            ArtifactRecord(
                step_id=item["step_id"],
                artifact_id=item["artifact_id"],
                artifact_type=item["artifact_type"],
                artifact_path=item["artifact_path"],
                summary=item["summary"],
                preview=item.get("preview", []),
                metadata=item.get("metadata", {}),
            )
            for item in payload.get("artifacts", [])
        ],
    )


def _save_manifest(manifest: AnalysisRunManifest) -> None:
    ANALYZER_ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(
        json.dumps(manifest.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _append_artifact_record(
    *,
    step_id: int,
    artifact_id: str,
    artifact_type: str,
    artifact_path: Path,
    summary: str,
    preview: list[dict] | None = None,
    metadata: dict[str, str | int | float | bool] | None = None,
) -> None:
    manifest = _load_manifest()
    record = ArtifactRecord(
        step_id=step_id,
        artifact_id=artifact_id,
        artifact_type=artifact_type,
        artifact_path=str(artifact_path),
        summary=summary,
        preview=preview or [],
        metadata=metadata or {},
    )
    updated = AnalysisRunManifest(
        dataset_path=manifest.dataset_path,
        selected_files=manifest.selected_files,
        artifacts=[*manifest.artifacts, record],
    )
    _save_manifest(updated)


@tool
def run_data_processing_python(code: str, output_name: str, step_id: int = 0) -> str:
    """
    Execute Python code for analyzer-stage data processing and save the result as CSV.

    Use this tool when the result of a step should be persisted as tabular data.

    Requirements for the code:
    - define the final result as either:
      - a pandas DataFrame named `result_df`, or
      - a list of dictionaries named `result_rows`
    - keep the code focused on one processing step

    Output:
    - saves the result as CSV
    - returns JSON text containing artifact_id, artifact_path, row_count, and column_names
    """

    globals_dict, _stdout = _exec_code(code)
    result_df = globals_dict.get("result_df")
    output_path = _artifact_path(output_name, ".csv")

    if result_df is not None:
        result_df.to_csv(output_path, index=False)
        preview = result_df.head(5).to_dict(orient="records")
        row_count = int(len(result_df))
        column_names = list(result_df.columns)
    else:
        result_rows = globals_dict.get("result_rows")
        if result_rows is None:
            raise ValueError("Code must define `result_df` or `result_rows`.")
        if not isinstance(result_rows, list):
            raise ValueError("`result_rows` must be a list of dictionaries.")
        preview = result_rows[:5]
        column_names = list(preview[0].keys()) if preview else []
        with output_path.open("w", encoding="utf-8", newline="") as fh:
            if column_names:
                writer = csv.DictWriter(fh, fieldnames=column_names)
                writer.writeheader()
                writer.writerows(result_rows)
            else:
                fh.write("")
        row_count = len(result_rows)

    _append_artifact_record(
        step_id=step_id,
        artifact_id=output_name,
        artifact_type="csv",
        artifact_path=output_path,
        summary=f"Saved CSV with {row_count} rows",
        preview=preview,
        metadata={
            "row_count": row_count,
            "column_count": len(column_names),
        },
    )

    return json.dumps(
        {
            "artifact_id": output_name,
            "artifact_type": "csv",
            "artifact_path": str(output_path),
            "row_count": row_count,
            "column_names": column_names,
            "preview": preview,
        },
        ensure_ascii=False,
    )


@tool
def run_plot_python(code: str, output_name: str, step_id: int = 0) -> str:
    """
    Execute Python code for analyzer-stage plotting and save the result as standalone HTML.

    Use this tool when the result of a step should be persisted as a Plotly HTML file
    that can be embedded via iframe.

    Requirements for the code:
    - define the final figure object in a variable named `fig`
    - `fig` must be a Plotly figure object
    - the figure must support `fig.to_html(full_html=True)`

    Output:
    - saves the figure as standalone HTML using `fig.to_html(full_html=True)`
    - returns JSON text containing artifact_id and artifact_path
    """

    globals_dict, _stdout = _exec_code(code)
    fig = globals_dict.get("fig")
    if fig is None:
        raise ValueError("Code must define a figure object named `fig`.")

    if not hasattr(fig, "to_html"):
        raise ValueError("`fig` must be a Plotly figure that supports to_html().")

    output_path = _artifact_path(output_name, ".html")
    html_document = fig.to_html(full_html=True)
    output_path.write_text(html_document, encoding="utf-8")

    _append_artifact_record(
        step_id=step_id,
        artifact_id=output_name,
        artifact_type="html",
        artifact_path=output_path,
        summary="Saved standalone Plotly HTML document",
        metadata={},
    )

    return json.dumps(
        {
            "artifact_id": output_name,
            "artifact_type": "html",
            "artifact_path": str(output_path),
        },
        ensure_ascii=False,
    )


@tool
def run_analysis_python(code: str, output_name: str, step_id: int = 0) -> str:
    """
    Execute Python code for analyzer-stage interpretation and save printed output as TXT.

    Use this tool when the result of a step should be persisted as textual analysis.

    Requirements for the code:
    - print the final textual result to stdout
    - keep the output concise and relevant to the current analysis step

    Output:
    - saves printed stdout as TXT
    - returns JSON text containing artifact_id, artifact_path, and text preview
    """

    _globals_dict, stdout = _exec_code(code)
    output_path = _artifact_path(output_name, ".txt")
    output_path.write_text(stdout or "(no output)", encoding="utf-8")

    _append_artifact_record(
        step_id=step_id,
        artifact_id=output_name,
        artifact_type="txt",
        artifact_path=output_path,
        summary="Saved textual analysis output",
        metadata={"text_length": len(stdout or "(no output)")},
    )

    return json.dumps(
        {
            "artifact_id": output_name,
            "artifact_type": "txt",
            "artifact_path": str(output_path),
            "preview": (stdout or "(no output)")[:1000],
        },
        ensure_ascii=False,
    )
