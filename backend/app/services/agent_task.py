"""Business logic for externally claimed agent work."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

from pydantic import ValidationError as PydanticValidationError

from app.agent_tasks import get_agent_task, list_agent_tasks_filtered
from app.core.exceptions import NotFoundError, ValidationError
from app.db.models.agent_task import AgentTask, AgentTaskStatus
from app.db.models.integration_token import IntegrationToken
from app.repositories import agent_task as agent_task_repo
from app.repositories import scheduled_task as scheduled_task_repo
from app.services.scheduled_task import _calculate_next_run


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _parse_schedule_input_or_raise(*, schedule, definition):
    """Parse persisted schedule input and normalize schema errors."""
    try:
        return definition.parse_schedule_input(schedule.input_params)
    except PydanticValidationError as exc:
        raise ValidationError(
            message=f"Invalid schedule input for agent task type: {schedule.agent_task_type}",
            details={
                "schedule_id": str(schedule.id),
                "agent_task_type": schedule.agent_task_type,
                "errors": exc.errors(include_url=False),
            },
        ) from exc


def _parse_result_or_raise(*, task, definition, result_data: dict):
    """Parse submitted agent results and normalize schema errors."""
    try:
        return definition.parse_result(result_data)
    except PydanticValidationError as exc:
        raise ValidationError(
            message=f"Invalid result payload for agent task type: {task.task_type}",
            details={
                "task_id": str(task.id),
                "task_type": task.task_type,
                "errors": exc.errors(include_url=False),
            },
        ) from exc


class AgentTaskService:
    """Claim, heartbeat, complete, and fail external agent tasks."""

    DEFAULT_LEASE_MINUTES = 30
    DEFAULT_MAX_ATTEMPTS = 3

    def __init__(self, db):
        self.db = db

    def list_task_types(
        self,
        *,
        providers: list[str] | None = None,
        areas: list[str] | None = None,
        task_types: list[str] | None = None,
    ) -> list[dict]:
        return list_agent_tasks_filtered(
            providers=providers,
            areas=areas,
            task_types=task_types,
        )

    async def claim_tasks(
        self,
        token: IntegrationToken,
        *,
        areas: list[str] | None = None,
        task_types: list[str] | None = None,
        limit: int = 1,
    ) -> list[AgentTask]:
        eligible_defs = self.list_task_types(
            providers=[token.provider],
            areas=areas,
            task_types=task_types,
        )
        eligible_defs = [
            definition
            for definition in eligible_defs
            if definition["required_scope"] in token.scopes
        ]
        if not eligible_defs:
            return []

        eligible_task_types = [definition["task_type"] for definition in eligible_defs]
        claimed: list[AgentTask] = []
        now = _utcnow()

        await self._fail_exhausted_expired_tasks(token.user_id, now=now)

        while len(claimed) < limit:
            reclaimed = await self._claim_retryable_task(
                token,
                now=now,
                task_types=eligible_task_types,
                areas=areas,
            )
            if reclaimed is not None:
                claimed.append(reclaimed)
                continue

            schedule = await scheduled_task_repo.lock_next_due_agent_task(
                self.db,
                user_id=token.user_id,
                before=now,
                agent_task_types=eligible_task_types,
            )
            if schedule is None:
                break

            definition = get_agent_task(schedule.agent_task_type or "")
            if definition is None:
                raise ValidationError(
                    message=f"Unknown agent task type: {schedule.agent_task_type}"
                )

            schedule_input = _parse_schedule_input_or_raise(
                schedule=schedule,
                definition=definition,
            )
            payload_model = await definition.build_payload(self.db, schedule, schedule_input)

            await scheduled_task_repo.update_last_run(
                self.db,
                schedule,
                last_run_at=now,
                next_run_at=_calculate_next_run(
                    schedule.cron_expression,
                    base_time=now,
                    timezone=schedule.timezone,
                ),
            )

            if payload_model is None:
                continue

            claimed.append(
                await agent_task_repo.create(
                    self.db,
                    schedule_id=schedule.id,
                    user_id=schedule.user_id,
                    task_type=definition.task_type,
                    area=definition.area,
                    required_scope=definition.required_scope,
                    payload=payload_model.model_dump(mode="json"),
                    claimed_by_token_id=token.id,
                    lease_expires_at=now + timedelta(minutes=self.DEFAULT_LEASE_MINUTES),
                    max_attempts=self.DEFAULT_MAX_ATTEMPTS,
                )
            )

        return claimed

    async def heartbeat_task(self, task_id: UUID, token: IntegrationToken) -> AgentTask:
        task = await self._get_claimed_task_for_token(task_id, token)
        return await agent_task_repo.update(
            self.db,
            task,
            lease_expires_at=_utcnow() + timedelta(minutes=self.DEFAULT_LEASE_MINUTES),
        )

    async def complete_task(
        self,
        task_id: UUID,
        token: IntegrationToken,
        *,
        result_data: dict,
    ) -> tuple[AgentTask, dict | None]:
        task = await self._get_claimed_task_for_token(task_id, token)
        definition = get_agent_task(task.task_type)
        if definition is None:
            raise ValidationError(message=f"Unknown agent task type: {task.task_type}")

        parsed_result = _parse_result_or_raise(
            task=task,
            definition=definition,
            result_data=result_data,
        )
        applied_summary = await definition.apply_result(self.db, task, parsed_result, token)

        updated = await agent_task_repo.update(
            self.db,
            task,
            status=AgentTaskStatus.COMPLETED.value,
            result={
                "submitted_result": parsed_result.model_dump(mode="json"),
                "applied_summary": applied_summary,
            },
            completed_at=_utcnow(),
            lease_expires_at=None,
            last_error=None,
        )
        return updated, applied_summary

    async def fail_task(
        self,
        task_id: UUID,
        token: IntegrationToken,
        *,
        error: str,
        retryable: bool,
        details: dict | None = None,
    ) -> tuple[AgentTask, dict | None]:
        task = await self._get_claimed_task_for_token(task_id, token)
        now = _utcnow()
        can_retry = retryable and task.attempt_count < task.max_attempts

        if can_retry:
            updated = await agent_task_repo.update(
                self.db,
                task,
                status=AgentTaskStatus.RETRYABLE.value,
                last_error=error,
                result={"details": details} if details else None,
                claimed_by_token_id=None,
                lease_expires_at=None,
                completed_at=None,
            )
        else:
            updated = await agent_task_repo.update(
                self.db,
                task,
                status=AgentTaskStatus.FAILED.value,
                last_error=error,
                result={"details": details} if details else None,
                lease_expires_at=None,
                completed_at=now,
            )

        return updated, {"retryable": can_retry}

    async def _claim_retryable_task(
        self,
        token: IntegrationToken,
        *,
        now: datetime,
        task_types: list[str],
        areas: list[str] | None,
    ) -> AgentTask | None:
        tasks = await agent_task_repo.list_expired_retryable_for_user(
            self.db,
            user_id=token.user_id,
            before=now,
            task_types=task_types,
            areas=areas,
            limit=1,
        )
        if not tasks:
            return None

        task = tasks[0]
        return await agent_task_repo.update(
            self.db,
            task,
            status=AgentTaskStatus.CLAIMED.value,
            claimed_by_token_id=token.id,
            lease_expires_at=now + timedelta(minutes=self.DEFAULT_LEASE_MINUTES),
            attempt_count=task.attempt_count + 1,
        )

    async def _fail_exhausted_expired_tasks(
        self,
        user_id: UUID,
        *,
        now: datetime,
    ) -> None:
        expired = await agent_task_repo.list_expired_exhausted_for_user(
            self.db,
            user_id=user_id,
            before=now,
        )
        for task in expired:
            await agent_task_repo.update(
                self.db,
                task,
                status=AgentTaskStatus.FAILED.value,
                completed_at=now,
                lease_expires_at=None,
                last_error=task.last_error or "Lease expired after maximum retry attempts",
            )

    async def _get_claimed_task_for_token(
        self,
        task_id: UUID,
        token: IntegrationToken,
    ) -> AgentTask:
        now = _utcnow()
        task = await agent_task_repo.get_by_id_for_update(self.db, task_id)
        if task is None or task.user_id != token.user_id:
            raise NotFoundError(message="Agent task not found")
        if task.claimed_by_token_id != token.id:
            raise ValidationError(message="Agent task is not claimed by this token")
        if task.status != AgentTaskStatus.CLAIMED.value:
            raise ValidationError(message="Agent task is not currently claimed")
        if task.lease_expires_at is None or task.lease_expires_at <= now:
            raise ValidationError(message="Agent task claim lease has expired")
        return task
