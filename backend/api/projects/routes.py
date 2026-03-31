from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Project, ProjectMember, User
from db.session import get_db

from api.auth.deps import get_current_user
from .deps import get_project_editor, get_project_viewer
from .schemas import ProjectCreate, ProjectMemberResponse, ProjectResponse, ProjectUpdate

router = APIRouter()


@router.get("", response_model=list[ProjectResponse])
async def list_projects(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ProjectResponse]:
    result = await db.execute(
        select(Project).join(ProjectMember).where(ProjectMember.user_id == user.id)
    )
    projects = result.scalars().all()
    return [ProjectResponse.model_validate(p) for p in projects]


@router.post("", response_model=ProjectResponse)
async def create_project(
    data: ProjectCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Project:
    project = Project(
        id=uuid4(),
        name=data.name,
        owner_id=user.id,
    )
    db.add(project)
    await db.flush()
    db.add(
        ProjectMember(
            id=uuid4(),
            project_id=project.id,
            user_id=user.id,
            role="owner",
        )
    )
    await db.commit()
    await db.refresh(project)
    return project


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project: Project = Depends(get_project_viewer),
) -> Project:
    return project


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    data: ProjectUpdate,
    project: Project = Depends(get_project_editor),
    db: AsyncSession = Depends(get_db),
) -> Project:
    if data.name is not None:
        project.name = data.name
    await db.commit()
    await db.refresh(project)
    return project


@router.delete("/{project_id}")
async def delete_project(
    project: Project = Depends(get_project_editor),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    await db.delete(project)
    await db.commit()
    return {"message": "Project deleted"}


@router.get("/{project_id}/members", response_model=list[ProjectMemberResponse])
async def list_members(
    project: Project = Depends(get_project_viewer),
    db: AsyncSession = Depends(get_db),
) -> list[ProjectMemberResponse]:
    result = await db.execute(
        select(ProjectMember).where(ProjectMember.project_id == project.id)
    )
    members = result.scalars().all()
    return [
        ProjectMemberResponse(user_id=m.user_id, role=m.role)
        for m in members
    ]
