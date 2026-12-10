from __future__ import annotations

import json
from pathlib import Path

from static_analysis.semgrep_runner import run_semgrep


def test_semgrep_runner_parses_json(monkeypatch, tmp_path: Path) -> None:
    output = {
        "results": [
            {
                "check_id": "python.lang.security.audit",
                "path": "app.py",
                "start": {"line": 7},
                "extra": {"message": "audit finding", "severity": "WARNING"},
            }
        ]
    }

    class Completed:
        returncode = 1
        stdout = json.dumps(output)
        stderr = ""

    monkeypatch.setattr(
        "static_analysis.semgrep_runner.subprocess.run",
        lambda *args, **kwargs: Completed(),
    )

    findings = run_semgrep(tmp_path)

    assert findings[0].rule_id == "python.lang.security.audit"
    assert findings[0].line == 7
