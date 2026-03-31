from uuid import UUID

from pydantic import BaseModel


class ProjectCreate(BaseModel):
    name: str


class ProjectUpdate(BaseModel):
    name: str | None = None


class ProjectResponse(BaseModel):
    id: UUID
    name: str
    owner_id: UUID

    model_config = {"from_attributes": True}


class ProjectMemberResponse(BaseModel):
    user_id: UUID
    role: str

    model_config = {"from_attributes": True}
