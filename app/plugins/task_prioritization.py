"""Task Prioritization Plugin — scores and ranks extracted tasks.

When USE_MOCK_LLM=true, prioritization runs purely locally.
"""

from __future__ import annotations

import json
from typing import List, Dict, Any

from app.config import get_settings


PRIORITIZATION_PROMPT = """You are a project manager and prioritization expert.
Given the following JSON array of tasks, assign each a priority score from 1 (highest/most urgent) to 5 (lowest).
Consider dependencies, business impact, and time sensitivity.

Re-order the array so the highest priority tasks come first.
Add a "priority" field (integer 1-5) to each task object.

Input tasks:
{{$input}}

Return ONLY the re-ordered JSON array with priority fields added:"""


class TaskPrioritizationPlugin:
    """Plugin that prioritizes tasks."""

    def prioritize_tasks(self, input: str = "") -> str:
        """Assign priority scores and re-order tasks by urgency."""
        return json.dumps(_mock_prioritize(input))


def _mock_prioritize(tasks_json: str) -> List[Dict[str, Any]]:
    """Assign priorities based on estimated_minutes and keywords."""
    try:
        tasks = json.loads(tasks_json)
    except (json.JSONDecodeError, TypeError):
        tasks = []

    high_priority_keywords = [
        "infrastructure", "deploy", "security", "api", "database", "pipeline",
        "analytics", "setup", "configure",
    ]
    medium_priority_keywords = [
        "design", "build", "create", "implement", "develop",
    ]

    for task in tasks:
        title_lower = task.get("title", "").lower()
        desc_lower = task.get("description", "").lower()
        combined = title_lower + " " + desc_lower

        if any(kw in combined for kw in high_priority_keywords):
            task["priority"] = 1
        elif any(kw in combined for kw in medium_priority_keywords):
            task["priority"] = 2
        elif task.get("estimated_minutes", 0) > 200:
            task["priority"] = 2
        elif task.get("estimated_minutes", 0) > 100:
            task["priority"] = 3
        else:
            task["priority"] = 4

    tasks.sort(key=lambda t: t.get("priority", 5))
    return tasks


def create_prioritization_function(kernel):
    """Register the prioritization plugin on the kernel."""
    kernel.add_plugin(TaskPrioritizationPlugin(), plugin_name="TaskPrioritization")
    return kernel
