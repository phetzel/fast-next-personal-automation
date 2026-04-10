"""Registry for typed external agent task definitions."""

from __future__ import annotations

from typing import Any

from app.agent_tasks.base import AgentTaskDefinition

_AGENT_TASK_REGISTRY: dict[str, AgentTaskDefinition] = {}


def register_agent_task(definition: AgentTaskDefinition) -> AgentTaskDefinition:
    """Register a task definition by its stable task_type."""
    if not getattr(definition, "task_type", None):
        raise ValueError("Agent task definitions must define task_type")
    if definition.task_type in _AGENT_TASK_REGISTRY:
        raise ValueError(f"Agent task '{definition.task_type}' is already registered")
    _AGENT_TASK_REGISTRY[definition.task_type] = definition
    return definition


def get_agent_task(task_type: str) -> AgentTaskDefinition | None:
    """Get a registered task definition."""
    return _AGENT_TASK_REGISTRY.get(task_type)


def list_agent_tasks() -> list[dict[str, Any]]:
    """List all task definitions with schemas for UI/API discovery."""
    tasks: list[dict[str, Any]] = []
    for definition in _AGENT_TASK_REGISTRY.values():
        tasks.append(
            {
                "task_type": definition.task_type,
                "description": definition.description,
                "area": definition.area,
                "tags": definition.tags,
                "required_scope": definition.required_scope,
                "allowed_providers": definition.allowed_providers,
                "schedule_input_schema": definition.schedule_input_schema(),
                "payload_schema": definition.payload_schema(),
                "result_schema": definition.result_schema(),
            }
        )
    return tasks


def list_agent_tasks_filtered(
    *,
    providers: list[str] | None = None,
    areas: list[str] | None = None,
    task_types: list[str] | None = None,
) -> list[dict[str, Any]]:
    """List task definitions filtered by provider, area, or task type."""
    tasks = list_agent_tasks()
    if providers:
        tasks = [
            task
            for task in tasks
            if any(provider in task["allowed_providers"] for provider in providers)
        ]
    if areas:
        tasks = [task for task in tasks if task["area"] in areas]
    if task_types:
        task_type_set = set(task_types)
        tasks = [task for task in tasks if task["task_type"] in task_type_set]
    return tasks
