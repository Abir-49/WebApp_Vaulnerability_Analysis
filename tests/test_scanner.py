from __future__ import annotations

from dataclasses import dataclass

import requests

from discovery.crawler import DiscoveredEndpoint, crawl
from executor import ExecutorRegistry
from scanner.runner import AssessmentRunner


class FakeResponse:
    def __init__(self, text: str = "", content_type: str = "text/html") -> None:
        self.text = text
        self.headers = {"Content-Type": content_type}

    def raise_for_status(self) -> None:
        return None


class FakeSession:
    def __init__(self, pages: dict[str, FakeResponse]) -> None:
        self.pages = pages
        self.requested: list[str] = []

    def get(self, url: str, *, timeout: float) -> FakeResponse:
        self.requested.append(url)
        return self.pages[url]


def test_discovery_finds_same_origin_links_and_forms() -> None:
    root = "https://example.test/"
    session = FakeSession(
        {
            root: FakeResponse(
                '<a href="/users#fragment">users</a>'
                '<a href="https://other.test/nope">external</a>'
                '<form action="/login"></form>'
            ),
            "https://example.test/users": FakeResponse("", "application/json"),
            "https://example.test/login": FakeResponse("", "application/json"),
        }
    )

    endpoints = crawl(root, session=session)

    assert [endpoint.url for endpoint in endpoints] == [
        root,
        "https://example.test/users",
        "https://example.test/login",
    ]
    login = endpoints[-1]
    assert login.method == "GET"
    assert login.source == "form"
    assert login.query_params == ()


@dataclass
class RecordingExecutor:
    name: str
    calls: list[tuple[str, float]]

    def execute(
        self,
        endpoint: DiscoveredEndpoint,
        session: requests.Session,
        *,
        timeout: float,
    ):
        self.calls.append((endpoint.url, timeout))
        return None


def test_runner_executes_every_executor_for_every_endpoint() -> None:
    first = RecordingExecutor("first", [])
    second = RecordingExecutor("second", [])
    endpoints = [
        DiscoveredEndpoint("https://example.test/"),
        DiscoveredEndpoint("https://example.test/a"),
    ]

    results = AssessmentRunner((first, second), timeout=3.0).run(endpoints)

    assert len(results) == 4
    assert first.calls == [(endpoint.url, 3.0) for endpoint in endpoints]
    assert second.calls == [(endpoint.url, 3.0) for endpoint in endpoints]


def test_default_registry_contains_four_requested_vulnerability_executors() -> None:
    assert [executor.name for executor in ExecutorRegistry.default().executors] == [
        "idor",
        "path-traversal",
        "sqli",
        "xss",
    ]
