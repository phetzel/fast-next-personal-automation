"""Runtime records for externally claimed agent work."""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class AgentTaskStatus(StrEnum):
    """Status of an externally claimed agent task."""

    CLAIMED = "claimed"
    RETRYABLE = "retryable"
    COMPLETED = "completed"
    FAILED = "failed"


class AgentTask(Base, TimestampMixin):
    """Runtime work item for a scheduled external agent task."""

    __tablename__ = "agent_tasks"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    schedule_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("scheduled_tasks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    task_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    area: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    required_scope: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=AgentTaskStatus.CLAIMED.value,
        index=True,
    )
    payload: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    result: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    claimed_by_token_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("integration_tokens.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    lease_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    schedule: Mapped["ScheduledTask"] = relationship("ScheduledTask", lazy="selectin")  # type: ignore[name-defined] # noqa: F821
    user: Mapped["User"] = relationship("User", lazy="selectin")  # type: ignore[name-defined] # noqa: F821
    claimed_by_token: Mapped["IntegrationToken | None"] = relationship(  # type: ignore[name-defined] # noqa: F821
        "IntegrationToken",
        foreign_keys=[claimed_by_token_id],
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<AgentTask {self.id} type={self.task_type} status={self.status}>"
