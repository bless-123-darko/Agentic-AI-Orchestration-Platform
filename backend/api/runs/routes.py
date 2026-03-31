from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import AuditLog, User, WorkflowRun
from db.session import get_db
from api.auth.deps import get_current_user
from orchestrator.checkpoint import load_checkpoint, save_checkpoint

from .schemas import EditBody, RunResponse

router = APIRouter()


async def _get_run_for_user(run_id: UUID, user: User, db: AsyncSession) -> WorkflowRun | None:
    result = await db.execute(select(WorkflowRun).where(WorkflowRun.id == run_id))
    run = result.scalar_one_or_none()
    if not run:
        return None
    # Optional: check user has access via workflow project membership
    return run


@router.get("/{run_id}/trace")
async def get_run_trace(
    run_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from db.models import AgentRunLog
    run = await _get_run_for_user(run_id, user, db)
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")
    result = await db.execute(select(AgentRunLog).where(AgentRunLog.run_id == run_id).order_by(AgentRunLog.id))
    logs = result.scalars().all()
    return {"run_id": str(run_id), "logs": [{"agent_id": l.agent_id, "attempt": l.attempt, "status": l.status, "duration_ms": l.duration_ms} for l in logs]}


@router.get("/{run_id}/export")
async def export_run(
    run_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from db.models import AgentRunLog, AuditLog as AuditLogModel
    run = await _get_run_for_user(run_id, user, db)
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")
    r1 = await db.execute(select(AgentRunLog).where(AgentRunLog.run_id == run_id))
    logs = r1.scalars().all()
    r2 = await db.execute(select(AuditLogModel).where(AuditLogModel.run_id == run_id))
    audits = r2.scalars().all()
    return {
        "run": {"id": str(run.id), "workflow_id": str(run.workflow_id), "status": run.status, "started_at": run.started_at.isoformat(), "completed_at": run.completed_at.isoformat() if run.completed_at else None, "total_tokens": run.total_tokens, "total_cost_usd": run.total_cost_usd},
        "agent_logs": [{"agent_id": l.agent_id, "attempt": l.attempt, "status": l.status, "input": l.input, "output": l.output, "duration_ms": l.duration_ms, "error": l.error} for l in logs],
        "audit_logs": [{"action": a.action, "payload": a.payload, "created_at": a.created_at.isoformat()} for a in audits],
    }


@router.get("/{run_id}", response_model=RunResponse)
async def get_run(
    run_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RunResponse:
    run = await _get_run_for_user(run_id, user, db)
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")
    return RunResponse(
        id=run.id,
        workflow_id=run.workflow_id,
        user_id=run.user_id,
        status=run.status,
        started_at=run.started_at.isoformat(),
        completed_at=run.completed_at.isoformat() if run.completed_at else None,
        total_tokens=run.total_tokens,
        total_cost_usd=run.total_cost_usd,
    )


@router.post("/{run_id}/approve")
async def approve_run(
    run_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    run = await _get_run_for_user(run_id, user, db)
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")
    if run.status != "awaiting_approval":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Run is not awaiting approval")
    db.add(AuditLog(user_id=user.id, run_id=run.id, action="approve", payload={}))
    run.status = "running"
    await db.commit()
    from worker.tasks import run_workflow as run_workflow_task
    run_workflow_task.delay(
        str(run.workflow_id),
        str(run.id),
        str(run.user_id) if run.user_id else "",
        {},
    )
    return {"message": "Approved", "status": "running"}


@router.post("/{run_id}/reject")
async def reject_run(
    run_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    run = await _get_run_for_user(run_id, user, db)
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")
    if run.status != "awaiting_approval":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Run is not awaiting approval")
    db.add(AuditLog(user_id=user.id, run_id=run.id, action="reject", payload={}))
    run.status = "aborted"
    await db.commit()
    return {"message": "Rejected", "status": "aborted"}


@router.post("/{run_id}/edit")
async def edit_run(
    run_id: UUID,
    body: EditBody,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    run = await _get_run_for_user(run_id, user, db)
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")
    if run.status != "awaiting_approval":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Run is not awaiting approval")
    state = await load_checkpoint(str(run.id))
    if state:
        state["input_payload"] = body.modified_input
        await save_checkpoint(str(run.id), state)
    db.add(AuditLog(user_id=user.id, run_id=run.id, action="edit", payload={"modified_input": body.modified_input}))
    await db.commit()
    run.status = "running"
    await db.commit()
    from worker.tasks import run_workflow as run_workflow_task
    run_workflow_task.delay(
        str(run.workflow_id),
        str(run.id),
        str(run.user_id) if run.user_id else "",
        body.modified_input,
    )
    return {"message": "Edited and resumed", "status": "running"}
