"""External agent task registry helpers."""

from app.agent_tasks.definitions import register_builtin_agent_tasks
from app.agent_tasks.registry import get_agent_task, list_agent_tasks, list_agent_tasks_filtered


def discover_agent_tasks() -> None:
    """Ensure built-in task definitions are registered."""
    register_builtin_agent_tasks()


__all__ = [
    "discover_agent_tasks",
    "get_agent_task",
    "list_agent_tasks",
    "list_agent_tasks_filtered",
]
