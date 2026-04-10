"""Tests for external agent task service behavior."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest
from pydantic import BaseModel

from app.core.exceptions import ValidationError
from app.services.agent_task import AgentTaskService


@pytest.mark.anyio
async def test_complete_task_rejects_expired_claim_lease() -> None:
    """Expired leases should not allow stale workers to complete tasks."""
    db = AsyncMock()
    service = AgentTaskService(db)
    user_id = uuid4()
    token = SimpleNamespace(
        id=uuid4(), user_id=user_id, provider="openclaw", scopes=["jobs:search"]
    )
    task = SimpleNamespace(
        id=uuid4(),
        user_id=user_id,
        task_type="jobs.search",
        status="claimed",
        claimed_by_token_id=token.id,
        lease_expires_at=datetime.now(UTC) - timedelta(minutes=1),
    )

    with (
        patch(
            "app.services.agent_task.agent_task_repo.get_by_id_for_update",
            AsyncMock(return_value=task),
        ),
        pytest.raises(ValidationError, match="claim lease has expired"),
    ):
        await service.complete_task(task.id, token, result_data={})


@pytest.mark.anyio
async def test_claim_tasks_rewraps_invalid_schedule_input() -> None:
    """Malformed persisted schedule config should surface as app ValidationError."""
    db = AsyncMock()
    service = AgentTaskService(db)
    user_id = uuid4()
    token = SimpleNamespace(
        id=uuid4(), user_id=user_id, provider="openclaw", scopes=["jobs:search"]
    )
    schedule = SimpleNamespace(
        id=uuid4(),
        user_id=user_id,
        agent_task_type="jobs.search",
        input_params={"max_results": 25},
    )

    class SearchScheduleInput(BaseModel):
        search_terms: str

    definition = SimpleNamespace(
        task_type="jobs.search",
        parse_schedule_input=lambda value: SearchScheduleInput(**(value or {})),
    )

    with (
        patch.object(
            service,
            "list_task_types",
            return_value=[
                {
                    "task_type": "jobs.search",
                    "required_scope": "jobs:search",
                }
            ],
        ),
        patch.object(service, "_fail_exhausted_expired_tasks", AsyncMock()),
        patch.object(service, "_claim_retryable_task", AsyncMock(return_value=None)),
        patch(
            "app.services.agent_task.scheduled_task_repo.lock_next_due_agent_task",
            AsyncMock(return_value=schedule),
        ),
        patch("app.services.agent_task.get_agent_task", return_value=definition),
        pytest.raises(
            ValidationError, match="Invalid schedule input for agent task type"
        ) as exc_info,
    ):
        await service.claim_tasks(token)

    assert exc_info.value.details["agent_task_type"] == "jobs.search"
    assert exc_info.value.details["schedule_id"] == str(schedule.id)
    assert exc_info.value.details["errors"]


@pytest.mark.anyio
async def test_complete_task_rewraps_invalid_result_payload() -> None:
    """Malformed external-agent results should return app ValidationError."""
    db = AsyncMock()
    service = AgentTaskService(db)
    user_id = uuid4()
    token = SimpleNamespace(
        id=uuid4(), user_id=user_id, provider="openclaw", scopes=["jobs:search"]
    )
    task = SimpleNamespace(
        id=uuid4(),
        user_id=user_id,
        task_type="jobs.search",
        status="claimed",
        claimed_by_token_id=token.id,
        lease_expires_at=datetime.now(UTC) + timedelta(minutes=5),
    )

    class SearchResult(BaseModel):
        jobs: list[dict]

    definition = SimpleNamespace(parse_result=lambda value: SearchResult(**(value or {})))

    with (
        patch.object(service, "_get_claimed_task_for_token", AsyncMock(return_value=task)),
        patch("app.services.agent_task.get_agent_task", return_value=definition),
        pytest.raises(
            ValidationError, match="Invalid result payload for agent task type"
        ) as exc_info,
    ):
        await service.complete_task(task.id, token, result_data={})

    assert exc_info.value.details["task_id"] == str(task.id)
    assert exc_info.value.details["task_type"] == "jobs.search"
    assert exc_info.value.details["errors"]
