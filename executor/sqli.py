from __future__ import annotations

from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import requests

from discovery.crawler import DiscoveredEndpoint
from executor.base import RawResult, response_text


class SQLInjectionExecutor:
    name = "sqli"

    def execute(
        self, endpoint: DiscoveredEndpoint, session: requests.Session, *, timeout: float
    ) -> RawResult:
        parsed = urlparse(endpoint.url)
        query = list(parse_qsl(parsed.query, keep_blank_values=True))
        query.append(("apt_sqli", "'"))
        probe = urlunparse(parsed._replace(query=urlencode(query)))
        response = session.get(probe, timeout=timeout)
        vulnerable = any(
            marker in response_text(response)
            for marker in ("sql syntax", "sqlite error", "mysql", "postgresql", "sequelize")
        )
        return RawResult(
            self.name,
            endpoint,
            not vulnerable,
            "SQL error signature observed"
            if vulnerable
            else "no SQL error signature observed",
        )
