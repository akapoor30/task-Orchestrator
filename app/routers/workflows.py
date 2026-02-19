"""Workflow API router — submit, list, and track workflows."""

from __future__ import annotations

import logging
import threading

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_async_session
from app.models import Task, Workflow, WorkflowStatus
from app.schemas import (
    WorkflowCreate,
    WorkflowListItem,
    WorkflowResponse,
    WorkflowSubmitResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/workflows", tags=["workflows"])


def _is_redis_available() -> bool:
    """Quick check if Redis is reachable."""
    try:
        from redis import Redis
        from app.config import get_settings
        r = Redis.from_url(get_settings().REDIS_URL)
        r.ping()
        return True
    except Exception:
        return False


def _run_workflow_sync(workflow_id: int):
    """Run the workflow pipeline synchronously in a background thread.

    Used as a fallback when Redis/Celery is not available.
    """
    from app.tasks import process_workflow_sync
    try:
        process_workflow_sync(workflow_id)
    except Exception as e:
        logger.exception(f"Sync workflow {workflow_id} failed: {e}")


@router.post("/", response_model=WorkflowSubmitResponse, status_code=202)
async def submit_workflow(
    body: WorkflowCreate,
    session: AsyncSession = Depends(get_async_session),
):
    """Submit a new workflow for AI-powered task extraction and execution."""
    workflow = Workflow(raw_input=body.raw_input, status=WorkflowStatus.PENDING)
    session.add(workflow)
    await session.commit()
    await session.refresh(workflow)

    celery_task_id = f"local-{workflow.id}"

    if _is_redis_available():
        # Dispatch to Celery via Redis
        from app.tasks import process_workflow
        celery_result = process_workflow.delay(workflow.id)
        celery_task_id = celery_result.id
        logger.info(f"Workflow {workflow.id} dispatched to Celery (task={celery_task_id})")
    else:
        # Fallback: run in a background thread (no Redis needed)
        logger.info(f"Redis unavailable — running workflow {workflow.id} synchronously in background thread")
        thread = threading.Thread(
            target=_run_workflow_sync,
            args=(workflow.id,),
            daemon=True,
        )
        thread.start()

    workflow.celery_task_id = celery_task_id
    await session.commit()

    return WorkflowSubmitResponse(
        workflow_id=workflow.id,
        celery_task_id=celery_task_id,
    )


@router.get("/", response_model=list[WorkflowListItem])
async def list_workflows(
    session: AsyncSession = Depends(get_async_session),
):
    """List all workflows ordered by most recent first."""
    stmt = (
        select(
            Workflow,
            func.count(Task.id).label("task_count"),
        )
        .outerjoin(Task, Task.workflow_id == Workflow.id)
        .group_by(Workflow.id)
        .order_by(Workflow.created_at.desc())
    )
    result = await session.execute(stmt)
    rows = result.all()

    return [
        WorkflowListItem(
            id=wf.id,
            raw_input=wf.raw_input,
            status=wf.status,
            created_at=wf.created_at,
            completed_at=wf.completed_at,
            task_count=count,
        )
        for wf, count in rows
    ]


@router.get("/{workflow_id}", response_model=WorkflowResponse)
async def get_workflow(
    workflow_id: int,
    session: AsyncSession = Depends(get_async_session),
):
    """Get full workflow details including all tasks."""
    stmt = (
        select(Workflow)
        .options(selectinload(Workflow.tasks))
        .where(Workflow.id == workflow_id)
    )
    result = await session.execute(stmt)
    workflow = result.scalar_one_or_none()

    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")

    # Sort tasks by priority
    workflow.tasks.sort(key=lambda t: t.priority)
    return workflow


@router.get("/{workflow_id}/status")
async def get_workflow_status(
    workflow_id: int,
    session: AsyncSession = Depends(get_async_session),
):
    """Lightweight status poll endpoint for the dashboard."""
    stmt = (
        select(Workflow)
        .options(selectinload(Workflow.tasks))
        .where(Workflow.id == workflow_id)
    )
    result = await session.execute(stmt)
    workflow = result.scalar_one_or_none()

    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")

    tasks_data = [
        {
            "id": t.id,
            "title": t.title,
            "priority": t.priority,
            "status": t.status.value,
            "description": t.description,
            "estimated_minutes": t.estimated_minutes,
            "result": t.result,
        }
        for t in sorted(workflow.tasks, key=lambda t: t.priority)
    ]

    return {
        "workflow_id": workflow.id,
        "status": workflow.status.value,
        "error_message": workflow.error_message,
        "created_at": workflow.created_at.isoformat() if workflow.created_at else None,
        "completed_at": workflow.completed_at.isoformat() if workflow.completed_at else None,
        "tasks": tasks_data,
        "total_tasks": len(tasks_data),
        "completed_tasks": sum(1 for t in tasks_data if t["status"] == "completed"),
    }
