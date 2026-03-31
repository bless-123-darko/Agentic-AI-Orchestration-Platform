from typing import Any
from uuid import UUID

from pydantic import BaseModel


class WorkflowCreate(BaseModel):
    name: str
    project_id: UUID


class WorkflowUpdate(BaseModel):
    name: str | None = None
    definition: dict[str, Any] | None = None


class WorkflowResponse(BaseModel):
    id: UUID
    project_id: UUID
    name: str
    definition: dict[str, Any]
    version: int

    model_config = {"from_attributes": True}


class TriggerRequest(BaseModel):
    input_payload: dict[str, Any] | None = None


class TriggerResponse(BaseModel):
    run_id: str
    status: str
