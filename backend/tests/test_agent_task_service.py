"""Tests for external agent task service behavior."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest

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
