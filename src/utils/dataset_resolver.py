from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


FILENAME_PATTERN = re.compile(r"^(?P<building_id>\d+)-(?P<date>\d{8})eventlog\.csv$")


@dataclass(frozen=True)
class ResolvedDatasetFile:
    path: Path
    building_id: str
    date: str


def resolve_dataset_files(data_dir: Path, date_from: str, date_to: str) -> list[Path]:
    resolved = resolve_dataset_metadata(data_dir, date_from, date_to)
    return [item.path for item in resolved]


def resolve_dataset_metadata(data_dir: Path, date_from: str, date_to: str) -> list[ResolvedDatasetFile]:
    if not data_dir.exists():
        raise FileNotFoundError(f"Data directory not found: {data_dir}")
    if not data_dir.is_dir():
        raise NotADirectoryError(f"Data directory is not a folder: {data_dir}")

    from_key = _normalize_date(date_from)
    to_key = _normalize_date(date_to)
    if from_key > to_key:
        raise ValueError(f"date_from must be <= date_to: {date_from} > {date_to}")

    matches: list[ResolvedDatasetFile] = []
    for path in sorted(data_dir.glob("*.csv")):
        match = FILENAME_PATTERN.match(path.name)
        if not match:
            continue
        date_key = match.group("date")
        if from_key <= date_key <= to_key:
            matches.append(
                ResolvedDatasetFile(
                    path=path,
                    building_id=match.group("building_id"),
                    date=date_key,
                )
            )

    if not matches:
        raise ValueError(
            f"No dataset files matched in {data_dir} for range {date_from} to {date_to}"
        )

    return matches


def infer_building_id(data_dir: Path, selected_files: list[Path]) -> str:
    if data_dir.name.isdigit():
        return data_dir.name

    building_ids = set()
    for path in selected_files:
        match = FILENAME_PATTERN.match(path.name)
        if match:
            building_ids.add(match.group("building_id"))
    if len(building_ids) == 1:
        return next(iter(building_ids))
    return ""


def _normalize_date(value: str) -> str:
    for fmt in ("%Y-%m-%d", "%Y%m%d"):
        try:
            return datetime.strptime(value, fmt).strftime("%Y%m%d")
        except ValueError:
            pass
    raise ValueError(f"Unsupported date format: {value}. Use YYYY-MM-DD or YYYYMMDD.")
