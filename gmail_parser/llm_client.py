import logging
import os

import httpx

logger = logging.getLogger(__name__)

_OLLAMA_BASE = os.getenv("DASHBOARD_LLM_BASE_URL", "http://localhost:11434")
_OLLAMA_MODEL = os.getenv("DASHBOARD_LLM_MODEL", "qwen3.5:35b-a3b")


class LLMError(Exception):
    pass


def call_llm(prompt: str, timeout: float = 300.0) -> str:
    try:
        r = httpx.post(
            f"{_OLLAMA_BASE}/api/chat",
            json={
                "model": _OLLAMA_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "stream": False,
                "think": False,
            },
            timeout=timeout,
        )
        r.raise_for_status()
        return r.json()["message"]["content"]
    except Exception as e:
        raise LLMError(f"LLM call failed: {e}") from e
