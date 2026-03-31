from uuid import UUID, uuid4

from fastapi import Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Project, User, Workflow, WorkflowRun
from db.session import get_db

from api.auth.deps import get_current_user
from api.projects.deps import get_project_editor_for_body, get_project_viewer

from .deps import get_workflow_editor, get_workflow_viewer
from .schemas import TriggerRequest, TriggerResponse, WorkflowCreate, WorkflowResponse, WorkflowUpdate

router = APIRouter()


@router.get("", response_model=list[WorkflowResponse])
async def list_workflows(
    project_id: UUID = Query(...),
    project: Project = Depends(get_project_viewer),
    db: AsyncSession = Depends(get_db),
) -> list[WorkflowResponse]:
    result = await db.execute(
        select(Workflow).where(Workflow.project_id == project_id)
    )
    workflows = result.scalars().all()
    return [WorkflowResponse.model_validate(w) for w in workflows]


@router.post("", response_model=WorkflowResponse)
async def create_workflow(
    data: WorkflowCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Workflow:
    await get_project_editor_for_body(data.project_id, db, user)
    workflow = Workflow(
        id=uuid4(),
        project_id=data.project_id,
        name=data.name,
        definition={"nodes": [], "edges": [], "viewport": {}},
        version=1,
    )
    db.add(workflow)
    await db.commit()
    await db.refresh(workflow)
    return workflow


@router.get("/{workflow_id}", response_model=WorkflowResponse)
async def get_workflow(
    workflow: Workflow = Depends(get_workflow_viewer),
) -> Workflow:
    return workflow


@router.patch("/{workflow_id}", response_model=WorkflowResponse)
async def update_workflow(
    data: WorkflowUpdate,
    workflow: Workflow = Depends(get_workflow_editor),
    db: AsyncSession = Depends(get_db),
) -> Workflow:
    if data.name is not None:
        workflow.name = data.name
    if data.definition is not None:
        workflow.definition = data.definition
        workflow.version += 1
    await db.commit()
    await db.refresh(workflow)
    return workflow


@router.delete("/{workflow_id}")
async def delete_workflow(
    workflow: Workflow = Depends(get_workflow_editor),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    await db.delete(workflow)
    await db.commit()
    return {"message": "Workflow deleted"}


@router.post("/{workflow_id}/trigger", response_model=TriggerResponse)
async def trigger_workflow(
    body: TriggerRequest | None = None,
    workflow: Workflow = Depends(get_workflow_editor),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TriggerResponse:
    input_payload = body.input_payload if body else None
    run = WorkflowRun(
        id=uuid4(),
        workflow_id=workflow.id,
        user_id=user.id,
        status="running",
    )
    db.add(run)
    await db.commit()
    try:
        from worker.tasks import run_workflow as run_workflow_task
        run_workflow_task.delay(
            str(workflow.id),
            str(run.id),
            str(user.id),
            input_payload or {},
        )
    except Exception:
        run.status = "failed"
        await db.commit()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to enqueue run")
    return TriggerResponse(run_id=str(run.id), status="running")
