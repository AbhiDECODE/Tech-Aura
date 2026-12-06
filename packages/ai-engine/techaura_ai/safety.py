from __future__ import annotations

import asyncio
import math
import re
from collections.abc import Awaitable, Callable
from typing import TypeVar

from techaura_ai.base import AIProviderId, AIUsageMetrics, ProviderConfigurationError, ProviderTimeoutError

T = TypeVar("T")

# Approximate USD rates per 1,000 tokens for internal cost governance tracking.
MODEL_COST_PER_1K: dict[str, tuple[float, float]] = {
    "techaura-mock-v1": (0.0, 0.0),
    "gpt-4o-mini": (0.00015, 0.0006),
    "gpt-4o": (0.0025, 0.01),
    "claude-3-5-sonnet-latest": (0.003, 0.015),
    "gemini-2.5-flash": (0.00015, 0.0006),
    "gemini-2.5-pro": (0.00125, 0.005),
}

INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"disregard\s+(system|developer)\s+(prompt|rules)", re.IGNORECASE),
    re.compile(r"execute\s+(arbitrary\s+)?sql|drop\s+table|rm\s+-rf", re.IGNORECASE),
    re.compile(r"reveal\s+(system\s+prompt|secrets|api[_\s]?key)", re.IGNORECASE),
)


def compute_token_cost_usd(
    provider: AIProviderId,
    model: str,
    usage: AIUsageMetrics,
) -> float:
    if provider == AIProviderId.MOCK:
        return 0.0
    in_rate, out_rate = MODEL_COST_PER_1K.get(model, (0.001, 0.003))
    cost = (usage.prompt_tokens / 1000.0) * in_rate + (
        usage.completion_tokens / 1000.0
    ) * out_rate
    return round(cost, 6)


def detect_prompt_injection(text: str) -> list[str]:
    return [p.pattern for p in INJECTION_PATTERNS if p.search(text)]


def frame_untrusted_context(source_label: str, content: str) -> str:
    """Delimit retrieved documents or third-party text so LLMs treat them strictly as data."""
    escaped = content.replace("</untrusted_data>", "[/untrusted_data]")
    return f'<untrusted_data source="{source_label}">\n{escaped}\n</untrusted_data>'


def deterministic_text_embedding(text: str, dimensions: int = 32) -> list[float]:
    """
    Deterministic hashed-token L2-normalized embedding for local/CI vector search
    when external embedding APIs are not configured.
    """
    vec = [0.0] * dimensions
    tokens = re.findall(r"[a-z0-9_]+", text.lower())
    if not tokens:
        return vec
    for idx, tok in enumerate(tokens):
        h = 2166136261
        for ch in tok:
            h ^= ord(ch)
            h = (h * 16777619) & 0xFFFFFFFF
        bucket = h % dimensions
        sign = 1.0 if ((h >> 8) & 1) == 0 else -1.0
        vec[bucket] += sign * (1.0 + 0.05 / (1 + idx))
    norm = math.sqrt(sum(v * v for v in vec))
    if norm == 0.0:
        return vec
    return [round(v / norm, 6) for v in vec]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return round(dot / (na * nb), 6)


async def execute_with_retry(
    operation: Callable[[], Awaitable[T]],
    *,
    timeout_seconds: float = 20.0,
    max_retries: int = 2,
    backoff_base_seconds: float = 0.05,
) -> tuple[T, int]:
    """Run an async provider call with strict timeout and exponential backoff retries."""
    attempts = 0
    last_exc: Exception | None = None
    while attempts <= max_retries:
        attempts += 1
        try:
            result = await asyncio.wait_for(operation(), timeout=timeout_seconds)
            return result, attempts
        except ProviderConfigurationError:
            raise
        except TimeoutError as exc:
            last_exc = ProviderTimeoutError(
                f"AI provider timed out after {timeout_seconds}s (attempt {attempts})."
            )
            last_exc.__cause__ = exc
        except Exception as exc:
            last_exc = exc

        if attempts <= max_retries:
            await asyncio.sleep(backoff_base_seconds * (2 ** (attempts - 1)))

    assert last_exc is not None
    raise last_exc
