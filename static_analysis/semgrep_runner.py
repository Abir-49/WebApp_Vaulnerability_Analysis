

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class StaticFinding:
    rule_id: str
    message: str
    file_path: str
    line: int | None = None
    severity: str = "INFO"


def run_semgrep(
    codebase_path: str | Path,
    *,
    config: str = "p/security-audit",
    executable: str = "semgrep",
) -> list[StaticFinding]:
    """Run Semgrep and parse its JSON findings."""
    command = [executable, "--config", config, "--json", str(codebase_path)]
    if shutil.which(executable) is None and executable == "semgrep":
        command = [
            sys.executable,
            "-m",
            "semgrep",
            "--config",
            config,
            "--json",
            str(codebase_path),
        ]
    completed = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode not in {0, 1}:
        raise RuntimeError(
            f"Semgrep failed with exit code {completed.returncode}: "
            f"{(completed.stderr or completed.stdout).strip()}"
        )
    try:
        payload = json.loads(completed.stdout or "{}")
    except json.JSONDecodeError as exc:
        raise RuntimeError("Semgrep returned invalid JSON") from exc

    return [
        StaticFinding(
            rule_id=result.get("check_id", "unknown"),
            message=result.get("extra", {}).get("message", ""),
            file_path=result.get("path", ""),
            line=result.get("start", {}).get("line"),
            severity=result.get("extra", {}).get("severity", "INFO"),
        )
        for result in payload.get("results", [])
    ]
