"""Pydantic schemas for API request / response serialization."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.models import TaskStatus, WorkflowStatus


# ── Workflow ───────────────────────────────────────────────


class WorkflowCreate(BaseModel):
    """Request body to create a new workflow."""

    raw_input: str = Field(
        ...,
        min_length=10,
        max_length=5000,
        description="Natural language description of the workflow to orchestrate.",
        json_schema_extra={"examples": ["Plan a product launch: create marketing materials, set up analytics, design landing page"]},
    )


class TaskResponse(BaseModel):
    """Serialized task in API responses."""

    id: int
    workflow_id: int
    title: str
    description: Optional[str] = None
    priority: int
    estimated_minutes: Optional[int] = None
    status: TaskStatus
    result: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class WorkflowResponse(BaseModel):
    """Full workflow response including tasks."""

    id: int
    raw_input: str
    status: WorkflowStatus
    celery_task_id: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    tasks: list[TaskResponse] = []

    model_config = {"from_attributes": True}


class WorkflowListItem(BaseModel):
    """Lightweight workflow for list endpoints."""

    id: int
    raw_input: str
    status: WorkflowStatus
    created_at: datetime
    completed_at: Optional[datetime] = None
    task_count: int = 0

    model_config = {"from_attributes": True}


class WorkflowSubmitResponse(BaseModel):
    """Response after submitting a workflow."""

    workflow_id: int
    celery_task_id: str
    message: str = "Workflow submitted successfully. Processing has begun."


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    redis: str
    database: str
    llm_mode: str
