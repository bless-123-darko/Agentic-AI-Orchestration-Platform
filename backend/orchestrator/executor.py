import asyncio
import json
from typing import Any

from orchestrator.handoff import AgentHandoff, TokenUsage, ToolCallLog
from tools.registry import get_many

from llm.base import BaseLLMProvider
from llm.openai import OpenAIProvider
from llm.anthropic import AnthropicProvider
from llm.groq import GroqProvider


def get_llm_provider(provider: str, model: str, **kwargs: Any) -> BaseLLMProvider:
    if provider == "openai":
        return OpenAIProvider(model=model or "gpt-4o", **kwargs)
    if provider == "anthropic":
        return AnthropicProvider(model=model or "claude-3-5-sonnet-20241022", **kwargs)
    if provider == "groq":
        return GroqProvider(model=model or "llama-3.1-70b-versatile", **kwargs)
    return OpenAIProvider(model=model or "gpt-4o", **kwargs)


async def run_agent(
    agent_id: str,
    run_id: str,
    node_config: dict[str, Any],
    input_data: dict[str, Any],
) -> AgentHandoff:
    """
    Execute a single agent with retries. Return AgentHandoff.
    """
    max_retries = int(node_config.get("max_retries", 3))
    retry_delay = float(node_config.get("retry_delay_seconds", 1.0))
    timeout_seconds = int(node_config.get("timeout_seconds", 120))
    last_error: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            handoff = await _run_agent_once(agent_id, run_id, node_config, input_data)
            return handoff
        except asyncio.TimeoutError as e:
            last_error = e
        except Exception as e:
            last_error = e
        if attempt < max_retries:
            await asyncio.sleep(retry_delay * (2 ** (attempt - 1)))
    return AgentHandoff(
        agent_id=agent_id,
        run_id=run_id,
        status="failed",
        output_data={},
        error=str(last_error) if last_error else "Max retries exceeded",
        token_usage=TokenUsage(),
        tool_calls=[],
    )


async def _run_agent_once(
    agent_id: str,
    run_id: str,
    node_config: dict[str, Any],
    input_data: dict[str, Any],
) -> AgentHandoff:
    provider_name = node_config.get("provider", "openai")
    model = node_config.get("model", "")
    temperature = float(node_config.get("temperature", 0.7))
    max_tokens = int(node_config.get("max_tokens", 4096))
    tool_names = node_config.get("tools", [])
    system_prompt = node_config.get("system_prompt", "")
    role_name = node_config.get("role_name", "Agent")

    llm = get_llm_provider(provider_name, model, temperature=temperature, max_tokens=max_tokens)
    tools = get_many(tool_names) if isinstance(tool_names, list) else []

    messages = [
        {"role": "system", "content": f"{role_name}\n\n{system_prompt}"},
        {"role": "user", "content": json.dumps(input_data)},
    ]

    response = await asyncio.wait_for(
        llm.invoke(
            messages,
            tools=tools if tools else None,
            temperature=temperature,
            max_tokens=max_tokens,
        ),
        timeout=float(node_config.get("timeout_seconds", 120)),
    )

    usage = response.get("usage", {})
    token_usage = TokenUsage(
        prompt_tokens=usage.get("prompt_tokens", 0),
        completion_tokens=usage.get("completion_tokens", 0),
        total_tokens=usage.get("total_tokens", 0),
    )
    tool_calls = [
        ToolCallLog(tool_name=tc.get("name", ""), input=tc.get("args", {}))
        for tc in response.get("tool_calls", [])
    ]
    content = response.get("content", "")
    try:
        output_data = json.loads(content) if content.strip().startswith("{") else {"result": content}
    except json.JSONDecodeError:
        output_data = {"result": content}

    status_val = "success"
    if node_config.get("require_approval"):
        status_val = "awaiting_approval"
    return AgentHandoff(
        agent_id=agent_id,
        run_id=run_id,
        status=status_val,
        output_data=output_data,
        confidence_score=1.0,
        token_usage=token_usage,
        tool_calls=tool_calls,
        error=None,
        next_agent_hint=None,
        metadata={},
    )
