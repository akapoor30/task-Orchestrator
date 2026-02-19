"""Celery task definitions — the orchestration pipeline.

Pipeline stages:
  1. Extract tasks from natural language (Semantic Kernel)
  2. Prioritize tasks (Semantic Kernel)
  3. Execute each task sequentially
"""

from __future__ import annotations

import json
import time
import logging
from datetime import datetime, timezone

from app.celery_app import celery_app
from app.config import get_settings
from app.database import get_sync_session
from app.models import Task, TaskStatus, Workflow, WorkflowStatus

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, name="orchestrator.process_workflow")
def process_workflow(self, workflow_id: int) -> dict:
    """
    Main orchestration task — runs the full pipeline for a workflow.

    Steps:
      1. Load workflow from DB
      2. Use SK to extract tasks from raw_input
      3. Use SK to prioritize extracted tasks
      4. Create Task records in DB
      5. Execute each task sequentially
      6. Mark workflow as completed
    """
    session = get_sync_session()
    settings = get_settings()

    try:
        # ── 1. Load workflow ──────────────────────────────
        workflow = session.query(Workflow).filter_by(id=workflow_id).first()
        if not workflow:
            raise ValueError(f"Workflow {workflow_id} not found")

        workflow.status = WorkflowStatus.EXTRACTING
        session.commit()
        logger.info(f"[Workflow {workflow_id}] Stage: EXTRACTING")

        # ── 2. Extract tasks ──────────────────────────────
        from app.kernel import create_kernel, invoke_kernel_function_sync
        from app.plugins.task_extraction import create_extraction_function
        from app.plugins.task_prioritization import create_prioritization_function

        kernel = create_kernel()
        create_extraction_function(kernel)
        create_prioritization_function(kernel)

        if settings.USE_MOCK_LLM:
            extracted_json = invoke_kernel_function_sync(
                kernel,
                plugin_name="TaskExtraction",
                function_name="extract_tasks",
                input=workflow.raw_input,
            )
        else:
            extracted_json = invoke_kernel_function_sync(
                kernel,
                plugin_name="TaskExtractionLLM",
                function_name="extract_tasks_llm",
                input=workflow.raw_input,
            )

        # Simulate processing time for visual feedback
        time.sleep(2)

        try:
            extracted_tasks = json.loads(extracted_json)
        except json.JSONDecodeError:
            extracted_tasks = []
            logger.warning(f"[Workflow {workflow_id}] Failed to parse extraction result")

        logger.info(
            f"[Workflow {workflow_id}] Extracted {len(extracted_tasks)} tasks"
        )

        # ── 3. Prioritize tasks ───────────────────────────
        workflow.status = WorkflowStatus.PRIORITIZING
        session.commit()
        logger.info(f"[Workflow {workflow_id}] Stage: PRIORITIZING")

        if settings.USE_MOCK_LLM:
            prioritized_json = invoke_kernel_function_sync(
                kernel,
                plugin_name="TaskPrioritization",
                function_name="prioritize_tasks",
                input=json.dumps(extracted_tasks),
            )
        else:
            prioritized_json = invoke_kernel_function_sync(
                kernel,
                plugin_name="TaskPrioritizationLLM",
                function_name="prioritize_tasks_llm",
                input=json.dumps(extracted_tasks),
            )

        time.sleep(1)

        try:
            prioritized_tasks = json.loads(prioritized_json)
        except json.JSONDecodeError:
            prioritized_tasks = extracted_tasks
            logger.warning(f"[Workflow {workflow_id}] Failed to parse prioritization result")

        logger.info(
            f"[Workflow {workflow_id}] Prioritized {len(prioritized_tasks)} tasks"
        )

        # ── 4. Create Task records ────────────────────────
        workflow.status = WorkflowStatus.EXECUTING
        session.commit()
        logger.info(f"[Workflow {workflow_id}] Stage: EXECUTING")

        task_records: list[Task] = []
        for task_data in prioritized_tasks:
            task = Task(
                workflow_id=workflow_id,
                title=task_data.get("title", "Untitled Task"),
                description=task_data.get("description", ""),
                priority=task_data.get("priority", 3),
                estimated_minutes=task_data.get("estimated_minutes"),
                status=TaskStatus.PENDING,
            )
            session.add(task)
            task_records.append(task)

        session.commit()

        # ── 5. Execute tasks sequentially ─────────────────
        for task in task_records:
            try:
                task.status = TaskStatus.RUNNING
                session.commit()

                # Simulate task execution (1-3 seconds based on priority)
                exec_time = max(1, 4 - task.priority)
                time.sleep(exec_time)

                task.status = TaskStatus.COMPLETED
                task.result = f"Task '{task.title}' completed successfully."
                task.completed_at = datetime.now(timezone.utc)
                session.commit()

                logger.info(
                    f"[Workflow {workflow_id}] Task '{task.title}' completed"
                )
            except Exception as e:
                task.status = TaskStatus.FAILED
                task.result = f"Error: {str(e)}"
                session.commit()
                logger.error(
                    f"[Workflow {workflow_id}] Task '{task.title}' failed: {e}"
                )

        # ── 6. Mark workflow completed ────────────────────
        workflow.status = WorkflowStatus.COMPLETED
        workflow.completed_at = datetime.now(timezone.utc)
        session.commit()

        logger.info(f"[Workflow {workflow_id}] COMPLETED")

        return {
            "workflow_id": workflow_id,
            "status": "completed",
            "tasks_processed": len(task_records),
        }

    except Exception as exc:
        logger.exception(f"[Workflow {workflow_id}] Pipeline FAILED: {exc}")
        try:
            workflow = session.query(Workflow).filter_by(id=workflow_id).first()
            if workflow:
                workflow.status = WorkflowStatus.FAILED
                workflow.error_message = str(exc)
                session.commit()
        except Exception:
            pass
        raise

    finally:
        session.close()


def process_workflow_sync(workflow_id: int) -> dict:
    """
    Run the workflow pipeline synchronously (no Celery required).

    Same logic as the Celery task above, used as a fallback when Redis is
    unavailable. Called from a background thread by the workflow router.
    """
    session = get_sync_session()
    settings = get_settings()

    try:
        # ── 1. Load workflow ──────────────────────────────
        workflow = session.query(Workflow).filter_by(id=workflow_id).first()
        if not workflow:
            raise ValueError(f"Workflow {workflow_id} not found")

        workflow.status = WorkflowStatus.EXTRACTING
        session.commit()
        logger.info(f"[Workflow {workflow_id}] Stage: EXTRACTING (sync)")

        # ── 2. Extract tasks ──────────────────────────────
        from app.kernel import create_kernel, invoke_kernel_function_sync
        from app.plugins.task_extraction import create_extraction_function
        from app.plugins.task_prioritization import create_prioritization_function

        kernel = create_kernel()
        create_extraction_function(kernel)
        create_prioritization_function(kernel)

        extracted_json = invoke_kernel_function_sync(
            kernel,
            plugin_name="TaskExtraction",
            function_name="extract_tasks",
            input=workflow.raw_input,
        )

        time.sleep(2)  # Visual feedback delay

        try:
            extracted_tasks = json.loads(extracted_json)
        except json.JSONDecodeError:
            extracted_tasks = []

        logger.info(f"[Workflow {workflow_id}] Extracted {len(extracted_tasks)} tasks")

        # ── 3. Prioritize tasks ───────────────────────────
        workflow.status = WorkflowStatus.PRIORITIZING
        session.commit()
        logger.info(f"[Workflow {workflow_id}] Stage: PRIORITIZING (sync)")

        prioritized_json = invoke_kernel_function_sync(
            kernel,
            plugin_name="TaskPrioritization",
            function_name="prioritize_tasks",
            input=json.dumps(extracted_tasks),
        )

        time.sleep(1)

        try:
            prioritized_tasks = json.loads(prioritized_json)
        except json.JSONDecodeError:
            prioritized_tasks = extracted_tasks

        logger.info(f"[Workflow {workflow_id}] Prioritized {len(prioritized_tasks)} tasks")

        # ── 4. Create Task records ────────────────────────
        workflow.status = WorkflowStatus.EXECUTING
        session.commit()

        task_records = []
        for task_data in prioritized_tasks:
            task = Task(
                workflow_id=workflow_id,
                title=task_data.get("title", "Untitled Task"),
                description=task_data.get("description", ""),
                priority=task_data.get("priority", 3),
                estimated_minutes=task_data.get("estimated_minutes"),
                status=TaskStatus.PENDING,
            )
            session.add(task)
            task_records.append(task)

        session.commit()

        # ── 5. Execute tasks sequentially ─────────────────
        for task in task_records:
            try:
                task.status = TaskStatus.RUNNING
                session.commit()

                exec_time = max(1, 4 - task.priority)
                time.sleep(exec_time)

                task.status = TaskStatus.COMPLETED
                task.result = f"Task '{task.title}' completed successfully."
                task.completed_at = datetime.now(timezone.utc)
                session.commit()

                logger.info(f"[Workflow {workflow_id}] Task '{task.title}' completed")
            except Exception as e:
                task.status = TaskStatus.FAILED
                task.result = f"Error: {str(e)}"
                session.commit()

        # ── 6. Mark workflow completed ────────────────────
        workflow.status = WorkflowStatus.COMPLETED
        workflow.completed_at = datetime.now(timezone.utc)
        session.commit()
        logger.info(f"[Workflow {workflow_id}] COMPLETED (sync)")

        return {
            "workflow_id": workflow_id,
            "status": "completed",
            "tasks_processed": len(task_records),
        }

    except Exception as exc:
        logger.exception(f"[Workflow {workflow_id}] Pipeline FAILED: {exc}")
        try:
            workflow = session.query(Workflow).filter_by(id=workflow_id).first()
            if workflow:
                workflow.status = WorkflowStatus.FAILED
                workflow.error_message = str(exc)
                session.commit()
        except Exception:
            pass
        raise

    finally:
        session.close()
