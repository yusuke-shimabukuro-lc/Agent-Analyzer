from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass(frozen=True)
class PlanStep:
    step_id: int
    title: str
    priority: str
    rationale: str
    action: str = ""
    inputs: list[str] = field(default_factory=list)
    outputs: list[str] = field(default_factory=list)
    notes: str = ""


@dataclass(frozen=True)
class AnalysisPlan:
    objective: str
    steps: list[PlanStep] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    @property
    def items(self) -> list[PlanStep]:
        return self.steps
