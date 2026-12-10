from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from discovery.crawler import DiscoveredEndpoint, crawl
from executor import ExecutorRegistry
from scanner.runner import AssessmentRunner, ExecutionResult
from static_analysis.semgrep_runner import StaticFinding, run_semgrep


@dataclass(frozen=True)
class PipelineResult:
    endpoints: list[DiscoveredEndpoint]
    executions: list[ExecutionResult]
    semgrep_findings: list[StaticFinding]


def run_pipeline(
    target_url: str,
    *,
    timeout: float = 10.0,
    max_endpoints: int = 100,
    codebase: str | Path | None = None,
) -> PipelineResult:
    """Run discovery, optional Semgrep, then all registered tests."""
    endpoints = crawl(
        target_url, timeout=timeout, max_endpoints=max_endpoints
    )
    findings = run_semgrep(codebase) if codebase else []
    executions = AssessmentRunner(
        ExecutorRegistry.default().executors, timeout=timeout
    ).run(endpoints)
    return PipelineResult(endpoints, executions, findings)
