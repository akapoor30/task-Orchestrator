"""Task Extraction Plugin — decomposes natural language into structured tasks.

When USE_MOCK_LLM=true, this plugin runs purely locally without importing semantic-kernel.
When USE_MOCK_LLM=false, it registers as a proper SK plugin.
"""

from __future__ import annotations

import json
from typing import List, Dict, Any

from app.config import get_settings


# ── Mock responses for local development ──────────────────

_MOCK_EXTRACTION = [
    {
        "title": "Research & Discovery",
        "description": "Conduct market research, competitor analysis, and gather requirements for the project.",
        "estimated_minutes": 120,
    },
    {
        "title": "Design & Prototyping",
        "description": "Create wireframes, mockups, and interactive prototypes for stakeholder review.",
        "estimated_minutes": 180,
    },
    {
        "title": "Content Creation",
        "description": "Write copy, create graphics, and prepare all content assets needed.",
        "estimated_minutes": 150,
    },
    {
        "title": "Technical Implementation",
        "description": "Build and deploy the technical components, including integrations and infrastructure.",
        "estimated_minutes": 240,
    },
    {
        "title": "Quality Assurance & Testing",
        "description": "Run comprehensive tests, gather feedback, and fix any issues found.",
        "estimated_minutes": 90,
    },
    {
        "title": "Launch & Monitoring",
        "description": "Execute the launch plan, monitor metrics, and handle post-launch optimizations.",
        "estimated_minutes": 60,
    },
]


EXTRACTION_PROMPT = """You are a task extraction expert. Given a natural language workflow description,
decompose it into a list of discrete, actionable tasks.

Return ONLY a JSON array. Each object must have:
- "title": short task name (max 80 chars)
- "description": detailed description of what needs to be done
- "estimated_minutes": integer estimate of time required

Input workflow:
{{$input}}

JSON output:"""


class TaskExtractionPlugin:
    """Plugin that extracts structured tasks from text."""

    def extract_tasks(self, input: str = "") -> str:
        """Extract structured tasks from a natural-language workflow description."""
        return json.dumps(_generate_mock_tasks(input))


def _generate_mock_tasks(raw_input: str) -> List[Dict[str, Any]]:
    """Generate mock tasks that feel relevant to the input."""
    input_lower = raw_input.lower()

    keywords_to_tasks: Dict[str, Dict[str, Any]] = {
        "marketing": {
            "title": "Create Marketing Campaign",
            "description": "Design and execute a comprehensive marketing campaign including social media, email, and content marketing strategies.",
            "estimated_minutes": 180,
        },
        "analytics": {
            "title": "Set Up Analytics Pipeline",
            "description": "Configure analytics tools, set up tracking events, create dashboards, and establish KPI monitoring.",
            "estimated_minutes": 120,
        },
        "landing page": {
            "title": "Design & Build Landing Page",
            "description": "Create a high-converting landing page with responsive design, A/B testing setup, and SEO optimization.",
            "estimated_minutes": 200,
        },
        "press release": {
            "title": "Draft Press Release",
            "description": "Write and distribute a professional press release to relevant media outlets and industry publications.",
            "estimated_minutes": 90,
        },
        "design": {
            "title": "UI/UX Design Sprint",
            "description": "Conduct design sprint including user research, wireframing, prototyping, and stakeholder feedback sessions.",
            "estimated_minutes": 240,
        },
        "test": {
            "title": "Quality Assurance Testing",
            "description": "Execute comprehensive QA testing including unit tests, integration tests, and user acceptance testing.",
            "estimated_minutes": 150,
        },
        "deploy": {
            "title": "Deployment & Infrastructure",
            "description": "Set up CI/CD pipeline, configure cloud infrastructure, and perform production deployment.",
            "estimated_minutes": 120,
        },
        "api": {
            "title": "API Development",
            "description": "Design, implement, and document RESTful APIs with authentication, rate limiting, and versioning.",
            "estimated_minutes": 300,
        },
        "email": {
            "title": "Email Campaign Setup",
            "description": "Design email templates, set up automation workflows, configure tracking, and schedule campaigns.",
            "estimated_minutes": 100,
        },
        "database": {
            "title": "Database Architecture",
            "description": "Design database schema, set up migrations, configure replication, and optimize query performance.",
            "estimated_minutes": 180,
        },
    }

    tasks: List[Dict[str, Any]] = []
    for keyword, task in keywords_to_tasks.items():
        if keyword in input_lower:
            tasks.append(task)

    if not tasks:
        tasks = list(_MOCK_EXTRACTION[:4])

    return tasks


def create_extraction_function(kernel):
    """Register the extraction plugin on the kernel."""
    kernel.add_plugin(TaskExtractionPlugin(), plugin_name="TaskExtraction")
    return kernel
