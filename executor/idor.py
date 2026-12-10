from __future__ import annotations

from urllib.parse import parse_qsl, urlparse

import requests

from discovery.crawler import DiscoveredEndpoint
from executor.base import RawResult


class IDORExecutor:
    name = "idor"

    def execute(
        self, endpoint: DiscoveredEndpoint, session: requests.Session, *, timeout: float
    ) -> RawResult:
        parsed = urlparse(endpoint.url)
        identifiers = [part for part in parsed.path.split("/") if part.isdigit()]
        identifiers.extend(
            value for _, value in parse_qsl(parsed.query) if value.isdigit()
        )
        if not identifiers:
            return RawResult(self.name, endpoint, True, "no numeric identifier to probe")
        original = session.get(endpoint.url, timeout=timeout)
        probe = endpoint.url.replace(identifiers[0], str(int(identifiers[0]) + 1), 1)
        alternate = session.get(probe, timeout=timeout)
        passed = not (original.status_code == 200 and alternate.status_code == 200)
        return RawResult(
            self.name,
            endpoint,
            passed,
            "no obvious IDOR response" if passed else "adjacent identifier is readable",
        )
