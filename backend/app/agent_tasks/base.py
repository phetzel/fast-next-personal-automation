"""Typed definitions for externally claimed agent work."""

from __future__ import annotations

from typing import Any, ClassVar, Generic, TypeVar

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.agent_task import AgentTask
from app.db.models.integration_token import IntegrationToken
from app.db.models.scheduled_task import ScheduledTask

ScheduleInputT = TypeVar("ScheduleInputT", bound=BaseModel)
PayloadT = TypeVar("PayloadT", bound=BaseModel)
ResultT = TypeVar("ResultT", bound=BaseModel)


class AgentTaskDefinition(Generic[ScheduleInputT, PayloadT, ResultT]):
    """Base class for a claimable external agent task definition."""

    task_type: str
    description: str
    area: str | None = None
    tags: ClassVar[list[str]] = []
    required_scope: str
    allowed_providers: ClassVar[list[str]]
    schedule_input_model: type[ScheduleInputT]
    payload_model: type[PayloadT]
    result_model: type[ResultT]

    @classmethod
    def schedule_input_schema(cls) -> dict[str, Any]:
        return cls.schedule_input_model.model_json_schema()

    @classmethod
    def payload_schema(cls) -> dict[str, Any]:
        return cls.payload_model.model_json_schema()

    @classmethod
    def result_schema(cls) -> dict[str, Any]:
        return cls.result_model.model_json_schema()

    @classmethod
    def parse_schedule_input(cls, raw_input: dict[str, Any] | None) -> ScheduleInputT:
        return cls.schedule_input_model(**(raw_input or {}))

    @classmethod
    def parse_result(cls, raw_result: dict[str, Any] | None) -> ResultT:
        return cls.result_model(**(raw_result or {}))

    async def build_payload(
        self,
        db: AsyncSession,
        schedule: ScheduledTask,
        schedule_input: ScheduleInputT,
    ) -> PayloadT | None:
        """Build the payload an external agent should receive on claim."""
        raise NotImplementedError

    async def apply_result(
        self,
        db: AsyncSession,
        task: AgentTask,
        result: ResultT,
        token: IntegrationToken,
    ) -> dict[str, Any] | None:
        """Persist a completed task result into the app."""
        raise NotImplementedError
