from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import requests

from discovery.crawler import DiscoveredEndpoint


@dataclass(frozen=True)
class RawResult:
    executor: str
    endpoint: DiscoveredEndpoint
    passed: bool
    message: str


class VulnerabilityExecutor(Protocol):
    name: str

    def execute(
        self,
        endpoint: DiscoveredEndpoint,
        session: requests.Session,
        *,
        timeout: float,
    ) -> RawResult: ...


def response_text(response: requests.Response) -> str:
    return response.text[:200_000].lower()
