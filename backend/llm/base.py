from abc import ABC, abstractmethod
from typing import Any


class BaseLLMProvider(ABC):
    """Abstract base for all LLM providers. All agent code uses this only."""

    @abstractmethod
    async def invoke(
        self,
        messages: list[dict[str, Any]],
        tools: list[Any] | None = None,
        *,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """
        Return unified response: {"content": str, "tool_calls": list, "usage": {"prompt_tokens", "completion_tokens", "total_tokens"}}.
        """
        ...
