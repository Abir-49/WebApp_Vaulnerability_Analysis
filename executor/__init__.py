from dataclasses import dataclass

from discovery.crawler import DiscoveredEndpoint
from executor.base import RawResult, VulnerabilityExecutor
from executor.idor import IDORExecutor
from executor.path_traversal import PathTraversalExecutor
from executor.sqli import SQLInjectionExecutor
from executor.xss import XSSExecutor


@dataclass(frozen=True)
class ExecutorRegistry:
    executors: tuple[VulnerabilityExecutor, ...]

    @classmethod
    def default(cls) -> "ExecutorRegistry":
        return cls(
            (IDORExecutor(), PathTraversalExecutor(), SQLInjectionExecutor(), XSSExecutor())
        )


__all__ = [
    "DiscoveredEndpoint",
    "ExecutorRegistry",
    "RawResult",
    "VulnerabilityExecutor",
]
