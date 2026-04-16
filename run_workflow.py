from __future__ import annotations

import argparse
from pathlib import Path

from src.config import AppConfig
from src.orchestrators.multi_agent_runner import MultiAgentRunner
from src.schemas.context import RunContext
from src.utils.dataset_resolver import infer_building_id, resolve_dataset_files


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the analytics multi-agent workflow")
    parser.add_argument(
        "--data-dir",
        default="data/10002",
        help="Path to the input dataset folder",
    )
    parser.add_argument(
        "--date-from",
        default="2026-03-23",
        help="Start date in YYYY-MM-DD or YYYYMMDD",
    )
    parser.add_argument(
        "--date-to",
        default="2026-03-29",
        help="End date in YYYY-MM-DD or YYYYMMDD",
    )
    parser.add_argument(
        "--show-progress",
        action="store_true",
        help="Print graph node progress while running",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    runner = MultiAgentRunner(AppConfig())
    data_dir = Path(args.data_dir)
    selected_files = tuple(resolve_dataset_files(data_dir, args.date_from, args.date_to))
    context = RunContext(
        data_dir=data_dir,
        date_from=args.date_from,
        date_to=args.date_to,
        selected_files=selected_files,
        building_id=infer_building_id(data_dir, list(selected_files)),
    )

    progress_callback = None
    if args.show_progress:
        def on_progress(state) -> None:
            print(
                f"[graph] status={state.current_status} current={state.current_node} "
                f"last={state.last_completed_node} next={state.next_node}",
                flush=True,
            )

        progress_callback = on_progress

    result = runner.run(context, progress_callback=progress_callback)
    print(f"analysis: {result.analysis_path}")
    print(f"report: {result.report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
