from typing import Any

from langchain_anthropic import ChatAnthropic

from core.config import settings
from llm.base import BaseLLMProvider


class AnthropicProvider(BaseLLMProvider):
    def __init__(self, model: str = "claude-3-5-sonnet-20241022", **kwargs: Any):
        self._model = model
        self._llm = ChatAnthropic(
            model=model,
            temperature=kwargs.get("temperature", 0.7),
            max_tokens=kwargs.get("max_tokens", 4096),
            api_key=getattr(settings, "ANTHROPIC_API_KEY", None) or "",
        )

    async def invoke(
        self,
        messages: list[dict[str, Any]],
        tools: list[Any] | None = None,
        *,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs: Any,
    ) -> dict[str, Any]:
        self._llm.temperature = temperature
        self._llm.max_tokens = max_tokens
        chain = self._llm.bind_tools(tools) if tools else self._llm
        response = await chain.ainvoke(messages)
        content = response.content if hasattr(response, "content") else str(response)
        tool_calls = []
        if hasattr(response, "tool_calls") and response.tool_calls:
            for tc in response.tool_calls:
                tool_calls.append({
                    "name": getattr(tc, "name", ""),
                    "args": getattr(tc, "args", {}),
                })
        usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
        if hasattr(response, "response_metadata") and "usage" in getattr(response, "response_metadata", {}):
            u = response.response_metadata["usage"]
            usage = {
                "prompt_tokens": u.get("input_tokens", 0),
                "completion_tokens": u.get("output_tokens", 0),
                "total_tokens": u.get("input_tokens", 0) + u.get("output_tokens", 0),
            }
        return {"content": content, "tool_calls": tool_calls, "usage": usage}
