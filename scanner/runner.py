from __future__ import annotations

from dataclasses import dataclass

import requests

from discovery.crawler import DiscoveredEndpoint
from executor.base import RawResult, VulnerabilityExecutor


@dataclass(frozen=True)
class ExecutionResult:
    endpoint: DiscoveredEndpoint
    executor: str
    result: RawResult | None
    error: str | None = None


class AssessmentRunner:
    """Runs every executor against every endpoint without prioritization."""

    def __init__(
        self,
        executors: tuple[VulnerabilityExecutor, ...],
        session: requests.Session | None = None,
        *,
        timeout: float = 10.0,
    ) -> None:
        if not executors:
            raise ValueError("at least one vulnerability executor is required")
        self.executors = executors
        self.session = session or requests.Session()
        self.timeout = timeout

    def run(self, endpoints: list[DiscoveredEndpoint]) -> list[ExecutionResult]:
        results: list[ExecutionResult] = []
        for endpoint in endpoints:
            for executor in self.executors:
                try:
                    result = executor.execute(
                        endpoint, self.session, timeout=self.timeout
                    )
                except requests.RequestException as exc:
                    results.append(
                        ExecutionResult(endpoint, executor.name, None, str(exc))
                    )
                else:
                    results.append(ExecutionResult(endpoint, executor.name, result))
        return results
