import asyncio
from uuid import UUID

from celery import Celery
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from core.config import settings
from db.models import Workflow, WorkflowRun
from orchestrator.engine import run_workflow_sync

celery_app = Celery(
    "worker",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)
celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
)

_engine = create_async_engine(settings.DATABASE_URL, echo=False)
_async_session = async_sessionmaker(_engine, class_=AsyncSession, expire_on_commit=False)


async def _execute_workflow(workflow_id: str, run_id: str, user_id: str, input_payload: dict) -> dict:
    from db.models import AgentRunLog
    from uuid import uuid4
    async with _async_session() as session:
        result = await session.execute(select(Workflow).where(Workflow.id == UUID(workflow_id)))
        workflow = result.scalar_one_or_none()
        if not workflow:
            return {"status": "failed", "error": "Workflow not found"}

        async def on_agent_complete(handoff, input_data_used):
            session.add(AgentRunLog(
                id=uuid4(),
                run_id=UUID(run_id),
                agent_id=handoff.agent_id,
                attempt=1,
                status=handoff.status,
                input=input_data_used,
                output=handoff.output_data,
                tool_calls=[t.model_dump() if hasattr(t, "model_dump") else t for t in handoff.tool_calls],
                token_usage=handoff.token_usage.model_dump() if hasattr(handoff.token_usage, "model_dump") else {},
                error=handoff.error,
            ))
            await session.commit()

        state = {}
        try:
            state = await run_workflow_sync(workflow, run_id, input_payload or {}, on_agent_complete=on_agent_complete)
        except Exception as e:
            run_result = await session.execute(select(WorkflowRun).where(WorkflowRun.id == UUID(run_id)))
            run = run_result.scalar_one_or_none()
            if run:
                run.status = "failed"
                await session.commit()
            return {"status": "failed", "error": str(e)}
        run_result = await session.execute(select(WorkflowRun).where(WorkflowRun.id == UUID(run_id)))
        run = run_result.scalar_one_or_none()
        if run:
            handoff = state.get("handoff") or {}
            if handoff.get("status") == "awaiting_approval":
                run.status = "awaiting_approval"
            elif handoff.get("status") == "failed":
                run.status = "failed"
            elif state["current_index"] >= len(state["node_order"]):
                run.status = "completed"
            run.total_tokens = handoff.get("token_usage", {}).get("total_tokens")
            await session.commit()
        return {"status": run.status if run else "completed", "run_id": run_id}


@celery_app.task(name="run_workflow")
def run_workflow(
    workflow_id: str,
    run_id: str,
    user_id: str,
    input_payload: dict,
) -> dict:
    return asyncio.run(_execute_workflow(workflow_id, run_id, user_id, input_payload or {}))
