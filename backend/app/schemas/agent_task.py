"""Schemas for externally claimed agent work."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import Field

from app.schemas.base import BaseSchema


class AgentTaskTypeInfo(BaseSchema):
    """Metadata about a registered agent task type."""

    task_type: str
    description: str
    area: str | None = None
    tags: list[str] = Field(default_factory=list)
    required_scope: str
    allowed_providers: list[str] = Field(default_factory=list)
    schedule_input_schema: dict[str, Any]
    payload_schema: dict[str, Any]
    result_schema: dict[str, Any]


class AgentTaskTypeListResponse(BaseSchema):
    """List of available agent task types."""

    task_types: list[AgentTaskTypeInfo]
    total: int


class AgentTaskClaimRequest(BaseSchema):
    """Parameters for claiming due agent tasks."""

    areas: list[str] | None = None
    task_types: list[str] | None = None
    limit: int = Field(default=1, ge=1, le=10)


class AgentTaskRead(BaseSchema):
    """Serialized runtime agent task."""

    id: UUID
    schedule_id: UUID
    user_id: UUID
    task_type: str
    area: str | None = None
    required_scope: str
    status: str
    payload: dict[str, Any] | None = None
    result: dict[str, Any] | None = None
    claimed_by_token_id: UUID | None = None
    lease_expires_at: datetime | None = None
    attempt_count: int
    max_attempts: int
    last_error: str | None = None
    completed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime | None = None


class AgentTaskClaimResponse(BaseSchema):
    """Claim response containing zero or more claimed tasks."""

    tasks: list[AgentTaskRead]
    total: int


class AgentTaskHeartbeatResponse(BaseSchema):
    """Heartbeat response after extending a claim lease."""

    task: AgentTaskRead


class AgentTaskCompleteRequest(BaseSchema):
    """Completion payload for a claimed task."""

    result: dict[str, Any] = Field(default_factory=dict)


class AgentTaskFailRequest(BaseSchema):
    """Failure payload for a claimed task."""

    error: str = Field(..., min_length=1, max_length=4000)
    retryable: bool = True
    details: dict[str, Any] | None = None


class AgentTaskMutationResponse(BaseSchema):
    """Generic mutation response for task completion/failure."""

    task: AgentTaskRead
    applied_summary: dict[str, Any] | None = None
