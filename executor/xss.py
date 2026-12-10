from __future__ import annotations

from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import requests

from discovery.crawler import DiscoveredEndpoint
from executor.base import RawResult


class XSSExecutor:
    name = "xss"

    def execute(
        self, endpoint: DiscoveredEndpoint, session: requests.Session, *, timeout: float
    ) -> RawResult:
        parsed = urlparse(endpoint.url)
        query = list(parse_qsl(parsed.query, keep_blank_values=True))
        canary = "apt-xss-canary-7f31"
        query.append(("apt_xss", f"<{canary}>"))
        probe = urlunparse(parsed._replace(query=urlencode(query)))
        response = session.get(probe, timeout=timeout)
        vulnerable = f"<{canary}>" in response.text
        return RawResult(
            self.name,
            endpoint,
            not vulnerable,
            "XSS canary reflected"
            if vulnerable
            else "no unencoded XSS reflection observed",
        )
