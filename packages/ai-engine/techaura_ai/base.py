from __future__ import annotations

from abc import ABC, abstractmethod
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class AIProviderId(StrEnum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GEMINI = "gemini"
    MOCK = "mock"


class ProviderConfigurationError(RuntimeError):
    """Raised when an AI provider is selected without required runtime configuration."""


class AIMessage(BaseModel):
    role: Literal["system", "user", "assistant", "tool"]
    content: str = Field(min_length=1)
    name: str | None = None


class ModelRequest(BaseModel):
    tenant_id: str = Field(min_length=1)
    provider: AIProviderId | None = None
    model: str | None = None
    messages: list[AIMessage] = Field(min_length=1)
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    max_tokens: int = Field(default=1024, ge=1, le=32768)
    correlation_id: str | None = None


class AIUsageMetrics(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class ModelResponse(BaseModel):
    provider: AIProviderId
    model: str
    content: str
    usage: AIUsageMetrics = Field(default_factory=AIUsageMetrics)
    latency_ms: int = 0


class ModelProvider(ABC):
    """Abstract base contract every AI model provider adapter must implement."""

    provider_id: AIProviderId
    default_model: str

    @abstractmethod
    async def complete(self, request: ModelRequest) -> ModelResponse:
        """Execute a normalized text completion request."""

    @abstractmethod
    async def healthcheck(self) -> bool:
        """Return True when the provider has valid configuration to accept traffic."""
