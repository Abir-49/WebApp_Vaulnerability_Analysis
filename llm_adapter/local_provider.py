from __future__ import annotations

from dataclasses import dataclass

import requests


@dataclass(frozen=True)
class LocalModelProvider:
    """Minimal Ollama adapter; prioritization is not called yet."""

    base_url: str = "http://localhost:11434"
    timeout: float = 5.0

    def discover_models(self) -> list[str]:
        response = requests.get(
            f"{self.base_url.rstrip('/')}/api/tags", timeout=self.timeout
        )
        response.raise_for_status()
        return [
            model["name"]
            for model in response.json().get("models", [])
            if model.get("name")
        ]

    def generate(self, prompt: str, model: str) -> str:
        response = requests.post(
            f"{self.base_url.rstrip('/')}/api/generate",
            json={"model": model, "prompt": prompt, "stream": False},
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json().get("response", "")
