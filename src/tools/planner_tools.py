from __future__ import annotations

from strands import tool

from src.tools.run_python import run_python


@tool
def run_planner_python(code: str) -> str:
    """
    Execute short Python code only for planning-time dataset inspection.

    Use this tool before creating an analysis plan when you need to quickly inspect
    the dataset structure or validate a planning assumption.

    Allowed uses:
    - open the dataset and inspect a few rows
    - check column counts and likely column meanings
    - test datetime parsing assumptions
    - inspect distinct values or simple frequency patterns
    - run small grouped counts that help define the analysis plan
    - when showing records, limit the output to at most 100 records

    Do not use this tool for:
    - final analysis deliverables
    - final plots for report output
    - report generation
    - long or expensive computations

    Keep code short, focused, and exploratory.
    If you print dataset rows or records, cap the number of displayed records at 20.
    Return only information needed to create the analysis plan.
    """

    return run_python(code)
