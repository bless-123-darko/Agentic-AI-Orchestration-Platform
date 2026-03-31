from uuid import UUID
from pydantic import BaseModel


class RunResponse(BaseModel):
    id: UUID
    workflow_id: UUID
    user_id: UUID | None
    status: str
    started_at: str
    completed_at: str | None
    total_tokens: int | None
    total_cost_usd: float | None

    model_config = {"from_attributes": True}


class ApproveRejectBody(BaseModel):
    pass


class EditBody(BaseModel):
    modified_input: dict
