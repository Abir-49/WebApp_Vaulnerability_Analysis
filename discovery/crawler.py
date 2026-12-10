from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from urllib.parse import parse_qsl, urldefrag, urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup


@dataclass(frozen=True)
class DiscoveredEndpoint:
    """One endpoint plus the request data found while crawling it."""

    url: str
    method: str = "GET"
    query_params: tuple[tuple[str, str], ...] = ()
    form_params: tuple[tuple[str, str], ...] = ()
    cookies: tuple[tuple[str, str], ...] = ()
    source: str = "html"


def _normalize_url(url: str) -> str | None:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None
    return urlunparse(
        (parsed.scheme, parsed.netloc, parsed.path or "/", "", parsed.query, "")
    )


def _endpoint(
    url: str,
    *,
    method: str = "GET",
    form_params: tuple[tuple[str, str], ...] = (),
    cookies: requests.cookies.RequestsCookieJar | None = None,
    source: str = "html",
) -> DiscoveredEndpoint:
    parsed = urlparse(url)
    return DiscoveredEndpoint(
        url=url,
        method=method.upper(),
        query_params=tuple(parse_qsl(parsed.query, keep_blank_values=True)),
        form_params=form_params,
        cookies=tuple(sorted((cookies or {}).items())),
        source=source,
    )


def crawl(
    start_url: str,
    session: requests.Session | None = None,
    *,
    timeout: float = 10.0,
    max_endpoints: int = 100,
) -> list[DiscoveredEndpoint]:
    """Crawl same-origin HTML links and forms into an endpoint map."""
    root = _normalize_url(start_url)
    if root is None:
        raise ValueError("start_url must be an absolute HTTP(S) URL")
    if max_endpoints < 1:
        raise ValueError("max_endpoints must be at least 1")

    client = session or requests.Session()
    origin = urlparse(root).netloc
    queue: deque[str] = deque([root])
    seen: set[str] = set()
    endpoints: list[DiscoveredEndpoint] = []
    endpoint_keys: set[tuple[str, str, tuple[tuple[str, str], ...]]] = set()

    while queue and len(endpoints) < max_endpoints:
        current = queue.popleft()
        if current in seen:
            continue
        seen.add(current)
        response = client.get(current, timeout=timeout)
        response.raise_for_status()
        cookies = getattr(response, "cookies", None) or getattr(client, "cookies", None)
        current_endpoint = _endpoint(current, cookies=cookies, source="html")
        endpoint_key = (
            current_endpoint.url,
            current_endpoint.method,
            current_endpoint.form_params,
        )
        if endpoint_key not in endpoint_keys:
            endpoint_keys.add(endpoint_key)
            endpoints.append(current_endpoint)
        if "html" not in response.headers.get("Content-Type", "").lower():
            continue

        soup = BeautifulSoup(response.text, "html.parser")
        for link in soup.find_all("a", href=True):
            candidate = _normalize_url(urljoin(current, urldefrag(link["href"])[0]))
            if candidate and urlparse(candidate).netloc == origin and candidate not in seen:
                link_endpoint = _endpoint(candidate, source="html")
                link_key = (
                    link_endpoint.url,
                    link_endpoint.method,
                    link_endpoint.form_params,
                )
                if link_key not in endpoint_keys:
                    endpoint_keys.add(link_key)
                    endpoints.append(link_endpoint)
                queue.append(candidate)
        for form in soup.find_all("form"):
            action = _normalize_url(urljoin(current, form.get("action") or current))
            if not action or urlparse(action).netloc != origin:
                continue
            method = form.get("method", "GET").upper()
            fields = tuple(
                (field.get("name"), field.get("value", ""))
                for field in form.find_all(["input", "textarea", "select"])
                if field.get("name")
            )
            form_endpoint = _endpoint(
                action,
                method=method,
                form_params=fields,
                cookies=cookies,
                source="form",
            )
            form_key = (form_endpoint.url, form_endpoint.method, form_endpoint.form_params)
            if form_key not in endpoint_keys:
                endpoint_keys.add(form_key)
                endpoints.append(form_endpoint)
            if action not in seen and method == "GET":
                queue.append(action)
    return endpoints[:max_endpoints]


def discover_browser_endpoints(
    target_url: str,
    *,
    timeout: float = 10.0,
    max_endpoints: int = 100,
) -> list[DiscoveredEndpoint]:
    """Observe same-origin document/XHR/fetch requests in a browser session."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError(
            "Browser discovery requires Playwright and Chromium installation"
        ) from exc

    origin = urlparse(target_url).netloc
    observed: dict[tuple[str, str], DiscoveredEndpoint] = {}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()

        def record(request: object) -> None:
            url = getattr(request, "url")
            resource_type = getattr(request, "resource_type")
            if resource_type not in {"document", "xhr", "fetch"}:
                return
            normalized = _normalize_url(url)
            if normalized and urlparse(normalized).netloc == origin:
                method = getattr(request, "method", "GET")
                observed[(method, normalized)] = _endpoint(
                    normalized, method=method, source="browser"
                )

        page.on("request", record)
        page.goto(target_url, wait_until="networkidle", timeout=int(timeout * 1000))
        browser.close()
    return list(observed.values())[:max_endpoints]
