"""SQLAlchemy ORM models for the Task Orchestration System."""

import enum
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    """Declarative base for all models."""
    pass


class WorkflowStatus(str, enum.Enum):
    PENDING = "pending"
    EXTRACTING = "extracting"
    PRIORITIZING = "prioritizing"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"


class TaskStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class Workflow(Base):
    """A workflow submitted by the user — a collection of extracted tasks."""

    __tablename__ = "workflows"

    id = Column(Integer, primary_key=True, autoincrement=True)
    raw_input = Column(Text, nullable=False)
    status = Column(
        Enum(WorkflowStatus), default=WorkflowStatus.PENDING, nullable=False
    )
    celery_task_id = Column(String(255), nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )
    completed_at = Column(DateTime, nullable=True)

    # Relationships
    tasks = relationship("Task", back_populates="workflow", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Workflow id={self.id} status={self.status}>"


class Task(Base):
    """An individual task extracted from a workflow by the LLM."""

    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    workflow_id = Column(Integer, ForeignKey("workflows.id"), nullable=False)
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    priority = Column(Integer, default=3, nullable=False)  # 1 (highest) – 5 (lowest)
    estimated_minutes = Column(Integer, nullable=True)
    status = Column(
        Enum(TaskStatus), default=TaskStatus.PENDING, nullable=False
    )
    result = Column(Text, nullable=True)
    created_at = Column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )
    completed_at = Column(DateTime, nullable=True)

    # Relationships
    workflow = relationship("Workflow", back_populates="tasks")

    def __repr__(self) -> str:
        return f"<Task id={self.id} title={self.title!r} priority={self.priority}>"
