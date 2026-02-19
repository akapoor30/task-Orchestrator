"""Task API router — list and inspect individual tasks."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_async_session
from app.models import Task, TaskStatus
from app.schemas import TaskResponse

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.get("/", response_model=list[TaskResponse])
async def list_tasks(
    status: Optional[TaskStatus] = Query(None, description="Filter by task status"),
    workflow_id: Optional[int] = Query(None, description="Filter by workflow ID"),
    session: AsyncSession = Depends(get_async_session),
):
    """List tasks with optional filters."""
    stmt = select(Task).order_by(Task.priority.asc(), Task.created_at.desc())

    if status:
        stmt = stmt.where(Task.status == status)
    if workflow_id:
        stmt = stmt.where(Task.workflow_id == workflow_id)

    result = await session.execute(stmt)
    return result.scalars().all()


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: int,
    session: AsyncSession = Depends(get_async_session),
):
    """Get a single task by ID."""
    stmt = select(Task).where(Task.id == task_id)
    result = await session.execute(stmt)
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    return task
