from __future__ import annotations

import argparse
import logging
from urllib.parse import urlparse

import requests

from llm_adapter.local_provider import LocalModelProvider
from discovery.crawler import crawl, discover_browser_endpoints
from executor import ExecutorRegistry
from scanner.runner import AssessmentRunner
from static_analysis.semgrep_runner import run_semgrep


LOGGER = logging.getLogger("apt")


def validate_target_url(value: str) -> str:
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise argparse.ArgumentTypeError(
            "target must be an absolute URL starting with http:// or https://"
        )
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Adaptive web application vulnerability assessment skeleton"
    )
    parser.add_argument(
        "target_url",
        type=validate_target_url,
        help="Base URL of the intentionally vulnerable target application",
    )
    parser.add_argument(
        "--mode",
        choices=("url-only", "url+codebase"),
        default="url-only",
        help="Assessment mode (default: url-only)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=10.0,
        help="HTTP timeout in seconds for discovery and vulnerability tests",
    )
    parser.add_argument(
        "--max-endpoints",
        type=int,
        default=100,
        help="Maximum number of same-origin endpoints to discover",
    )
    parser.add_argument(
        "--browser-discovery",
        action="store_true",
        help="Also use headless Chromium to observe browser routes and API requests",
    )
    parser.add_argument(
        "--codebase",
        help="Codebase path for the url+codebase Semgrep step",
    )
    parser.add_argument(
        "--llm-provider",
        choices=("none", "local"),
        default="none",
        help="Optional local AI provider discovery; no test selection is performed yet",
    )
    parser.add_argument(
        "--ollama-url",
        default="http://localhost:11434",
        help="Ollama base URL when --llm-provider local is selected",
    )
    return parser


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    args = build_parser().parse_args()
    LOGGER.info("Target URL: %s", args.target_url)
    LOGGER.info("Assessment mode: %s", args.mode)
    if args.mode == "url+codebase" and not args.codebase:
        LOGGER.error("--codebase is required when --mode url+codebase is selected")
        return 2
    try:
        endpoints = crawl(
            args.target_url, timeout=args.timeout, max_endpoints=args.max_endpoints
        )
        if args.browser_discovery:
            browser_endpoints = discover_browser_endpoints(
                args.target_url,
                timeout=args.timeout,
                max_endpoints=args.max_endpoints,
            )
            endpoints = list(
                {
                    endpoint.url: endpoint
                    for endpoint in endpoints + browser_endpoints
                }.values()
            )
    except requests.RequestException as exc:
        LOGGER.error(
            "Could not reach target %s: %s. "
            "Start the target and verify it responds before scanning.",
            args.target_url,
            exc,
        )
        return 2
    if args.codebase:
        try:
            findings = run_semgrep(args.codebase)
        except (OSError, RuntimeError) as exc:
            LOGGER.error("Semgrep step failed: %s", exc)
            return 2
        LOGGER.info("Semgrep found %d finding(s)", len(findings))
    if args.llm_provider == "local":
        try:
            models = LocalModelProvider(args.ollama_url).discover_models()
        except requests.RequestException as exc:
            LOGGER.error("Could not reach local Ollama provider: %s", exc)
            return 2
        LOGGER.info("Local AI models discovered: %s", ", ".join(models) or "none")
        LOGGER.info("AI prioritization is disabled; all four tests will run")
    executors = ExecutorRegistry.default().executors
    results = AssessmentRunner(executors, timeout=args.timeout).run(endpoints)
    LOGGER.info(
        "Discovered %d endpoint(s); executed %d test(s)",
        len(endpoints),
        len(results),
    )
    for result in results:
        status = "PASS" if result.result and result.result.passed else "FAIL"
        message = result.error or (result.result.message if result.result else "")
        LOGGER.info(
            "[%s] %s @ %s: %s",
            status,
            result.executor,
            result.endpoint.url,
            message,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
