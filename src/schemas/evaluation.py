from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass(frozen=True)
class EvaluationResult:
    verdict: str
    reasons: list[str] = field(default_factory=list)
    followup_tasks: list[str] = field(default_factory=list)
    failed_step_ids: list[int] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)
