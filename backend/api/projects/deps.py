from uuid import UUID

from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Project, ProjectMember, User
from db.session import get_db

from api.auth.deps import get_current_user

ROLE_ORDER = {"viewer": 0, "editor": 1, "owner": 2}


async def get_project_member(
    project_id: UUID,
    db: AsyncSession,
    user: User,
) -> tuple[Project, ProjectMember] | None:
    result = await db.execute(
        select(Project, ProjectMember).join(
            ProjectMember,
            (ProjectMember.project_id == Project.id) & (ProjectMember.user_id == user.id),
        ).where(Project.id == project_id)
    )
    row = result.one_or_none()
    if row is None:
        return None
    return (row[0], row[1])


async def _project_with_role(
    project_id: UUID,
    min_role: str,
    db: AsyncSession,
    user: User,
) -> Project:
    pair = await get_project_member(project_id, db, user)
    if pair is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    project, member = pair
    if ROLE_ORDER.get(member.role, -1) < ROLE_ORDER.get(min_role, -1):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permission",
        )
    return project


async def get_project_viewer(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Project:
    return await _project_with_role(project_id, "viewer", db, user)


async def get_project_editor(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Project:
    return await _project_with_role(project_id, "editor", db, user)


async def get_project_editor_for_body(
    project_id: UUID,
    db: AsyncSession,
    user: User,
) -> Project:
    """Use when project_id comes from request body (e.g. workflow create)."""
    return await _project_with_role(project_id, "editor", db, user)
