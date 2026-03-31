from typing import Any, Literal

from pydantic import BaseModel, Field


class TokenUsage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class ToolCallLog(BaseModel):
    tool_name: str
    input: dict[str, Any] = Field(default_factory=dict)
    output: str | None = None
    error: str | None = None


class AgentHandoff(BaseModel):
    agent_id: str
    run_id: str
    status: Literal["success", "failed", "awaiting_approval"]
    output_data: dict[str, Any] = Field(default_factory=dict)
    confidence_score: float = 0.0
    token_usage: TokenUsage = Field(default_factory=TokenUsage)
    tool_calls: list[ToolCallLog] = Field(default_factory=list)
    error: str | None = None
    next_agent_hint: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


def validate_handoff_for_input(
    handoff: AgentHandoff,
    target_input_schema: dict[str, Any] | None,
) -> tuple[bool, str | None]:
    """
    Validate handoff output_data against target agent's declared input schema.
    Returns (is_valid, error_message).
    """
    if not target_input_schema:
        return True, None
    # Simple check: required keys from schema exist in output_data
    required = target_input_schema.get("required", [])
    if isinstance(required, list):
        for key in required:
            if key not in handoff.output_data:
                return False, f"Missing required field for next agent: {key}"
    return True, None
