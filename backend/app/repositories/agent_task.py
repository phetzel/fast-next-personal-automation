"""Repository helpers for runtime agent task records."""

from datetime import UTC, datetime
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import Select, and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.agent_task import AgentTask, AgentTaskStatus
from app.repositories.base import BaseRepository


def _utcnow() -> datetime:
    return datetime.now(UTC)


class _AgentTaskCreateSchema(BaseModel):
    pass


class _AgentTaskUpdateSchema(BaseModel):
    pass


class AgentTaskRepository(
    BaseRepository[AgentTask, _AgentTaskCreateSchema, _AgentTaskUpdateSchema]
):
    """Repository for agent task operations."""

    def __init__(self) -> None:
        super().__init__(AgentTask)

    async def create_task(
        self,
        db: AsyncSession,
        *,
        schedule_id: UUID,
        user_id: UUID,
        task_type: str,
        area: str | None,
        required_scope: str,
        payload: dict | None,
        claimed_by_token_id: UUID,
        lease_expires_at: datetime,
        max_attempts: int,
    ) -> AgentTask:
        return await self.create_with_kwargs(
            db,
            schedule_id=schedule_id,
            user_id=user_id,
            task_type=task_type,
            area=area,
            required_scope=required_scope,
            payload=payload,
            status=AgentTaskStatus.CLAIMED.value,
            claimed_by_token_id=claimed_by_token_id,
            lease_expires_at=lease_expires_at,
            attempt_count=1,
            max_attempts=max_attempts,
        )

    async def get_by_id_for_update(
        self,
        db: AsyncSession,
        task_id: UUID,
    ) -> AgentTask | None:
        result = await db.execute(
            select(self.model).where(self.model.id == task_id).with_for_update()
        )
        return result.scalar_one_or_none()

    async def list_expired_retryable_for_user(
        self,
        db: AsyncSession,
        *,
        user_id: UUID,
        before: datetime | None = None,
        task_types: list[str] | None = None,
        areas: list[str] | None = None,
        limit: int = 1,
    ) -> list[AgentTask]:
        due_before = before or _utcnow()
        conditions = [
            self.model.user_id == user_id,
            or_(
                self.model.status == AgentTaskStatus.RETRYABLE.value,
                and_(
                    self.model.status == AgentTaskStatus.CLAIMED.value,
                    self.model.lease_expires_at.is_not(None),
                    self.model.lease_expires_at <= due_before,
                ),
            ),
            self.model.attempt_count < self.model.max_attempts,
        ]

        if task_types:
            conditions.append(self.model.task_type.in_(task_types))
        if areas:
            conditions.append(self.model.area.in_(areas))

        result = await db.execute(
            select(self.model)
            .where(and_(*conditions))
            .order_by(
                self.model.lease_expires_at.asc().nullsfirst(),
                self.model.created_at.asc(),
            )
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        return list(result.scalars().all())

    async def list_expired_exhausted_for_user(
        self,
        db: AsyncSession,
        *,
        user_id: UUID,
        before: datetime | None = None,
    ) -> list[AgentTask]:
        due_before = before or _utcnow()
        result = await db.execute(
            select(self.model)
            .where(
                self.model.user_id == user_id,
                self.model.status == AgentTaskStatus.CLAIMED.value,
                self.model.lease_expires_at.is_not(None),
                self.model.lease_expires_at <= due_before,
                self.model.attempt_count >= self.model.max_attempts,
            )
            .with_for_update(skip_locked=True)
        )
        return list(result.scalars().all())

    async def list_by_schedule(
        self,
        db: AsyncSession,
        *,
        schedule_id: UUID,
        statuses: list[AgentTaskStatus] | None = None,
    ) -> list[AgentTask]:
        query: Select = select(self.model).where(self.model.schedule_id == schedule_id)
        if statuses:
            query = query.where(self.model.status.in_([status.value for status in statuses]))
        query = query.order_by(self.model.created_at.desc())
        result = await db.execute(query)
        return list(result.scalars().all())

    async def update_task(
        self,
        db: AsyncSession,
        task: AgentTask,
        **update_data,
    ) -> AgentTask:
        return await self.update(db, db_obj=task, obj_in=update_data)


_repository = AgentTaskRepository()


async def create(
    db: AsyncSession,
    *,
    schedule_id: UUID,
    user_id: UUID,
    task_type: str,
    area: str | None,
    required_scope: str,
    payload: dict | None,
    claimed_by_token_id: UUID,
    lease_expires_at: datetime,
    max_attempts: int,
) -> AgentTask:
    return await _repository.create_task(
        db,
        schedule_id=schedule_id,
        user_id=user_id,
        task_type=task_type,
        area=area,
        required_scope=required_scope,
        payload=payload,
        claimed_by_token_id=claimed_by_token_id,
        lease_expires_at=lease_expires_at,
        max_attempts=max_attempts,
    )


async def get_by_id_for_update(db: AsyncSession, task_id: UUID) -> AgentTask | None:
    return await _repository.get_by_id_for_update(db, task_id)


async def list_expired_retryable_for_user(
    db: AsyncSession,
    *,
    user_id: UUID,
    before: datetime | None = None,
    task_types: list[str] | None = None,
    areas: list[str] | None = None,
    limit: int = 1,
) -> list[AgentTask]:
    return await _repository.list_expired_retryable_for_user(
        db,
        user_id=user_id,
        before=before,
        task_types=task_types,
        areas=areas,
        limit=limit,
    )


async def list_expired_exhausted_for_user(
    db: AsyncSession,
    *,
    user_id: UUID,
    before: datetime | None = None,
) -> list[AgentTask]:
    return await _repository.list_expired_exhausted_for_user(db, user_id=user_id, before=before)


async def list_by_schedule(
    db: AsyncSession,
    *,
    schedule_id: UUID,
    statuses: list[AgentTaskStatus] | None = None,
) -> list[AgentTask]:
    return await _repository.list_by_schedule(db, schedule_id=schedule_id, statuses=statuses)


async def update(
    db: AsyncSession,
    task: AgentTask,
    **update_data,
) -> AgentTask:
    return await _repository.update_task(db, task, **update_data)
