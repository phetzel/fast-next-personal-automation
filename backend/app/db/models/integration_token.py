"""Integration API token model for external automation clients."""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import Boolean, DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class IntegrationProvider(StrEnum):
    """Supported external automation providers."""

    OPENCLAW = "openclaw"


class IntegrationScope(StrEnum):
    """Scopes supported by machine-to-machine integration tokens."""

    JOBS_SEARCH = "jobs:search"
    JOBS_INGEST = "jobs:ingest"
    JOBS_ANALYZE = "jobs:analyze"
    JOBS_PREP = "jobs:prep"
    JOBS_APPLY = "jobs:apply"


DEFAULT_OPENCLAW_SCOPES = [
    IntegrationScope.JOBS_SEARCH.value,
    IntegrationScope.JOBS_INGEST.value,
    IntegrationScope.JOBS_ANALYZE.value,
    IntegrationScope.JOBS_PREP.value,
    IntegrationScope.JOBS_APPLY.value,
]


class IntegrationToken(Base, TimestampMixin):
    """Scoped token for external agents (e.g. OpenClaw) to call ingestion APIs."""

    __tablename__ = "integration_tokens"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    provider: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=IntegrationProvider.OPENCLAW.value,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    scopes: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
