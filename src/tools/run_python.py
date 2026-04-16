from __future__ import annotations

import contextlib
import io


def run_python(code: str) -> str:
    """Local stub for code execution. Replace with Bedrock AgentCore later."""
    stdout = io.StringIO()
    globals_dict: dict[str, object] = {}
    with contextlib.redirect_stdout(stdout):
        exec(code, globals_dict, globals_dict)
    return stdout.getvalue().strip() or "(no output)"
