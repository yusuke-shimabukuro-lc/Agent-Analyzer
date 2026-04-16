from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RunContext:
    data_dir: Path
    date_from: str
    date_to: str
    selected_files: tuple[Path, ...]
    building_id: str = ""
    system_id: str = ""

    @property
    def dataset_summary(self) -> str:
        lines = [
            f"data_dir: {self.data_dir}",
            f"date_from: {self.date_from}",
            f"date_to: {self.date_to}",
            f"building_id: {self.building_id or '(unknown)'}",
            f"selected_files_count: {len(self.selected_files)}",
            "selected_files:",
        ]
        lines.extend(f"- {path}" for path in self.selected_files)
        return "\n".join(lines)
