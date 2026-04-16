from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass(frozen=True)
class ArtifactRecord:
    step_id: int
    artifact_id: str
    artifact_type: str
    artifact_path: str
    summary: str
    preview: list[dict] = field(default_factory=list)
    metadata: dict[str, str | int | float | bool] = field(default_factory=dict)


@dataclass(frozen=True)
class AnalysisRunManifest:
    dataset_path: str
    selected_files: list[str] = field(default_factory=list)
    artifacts: list[ArtifactRecord] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)
