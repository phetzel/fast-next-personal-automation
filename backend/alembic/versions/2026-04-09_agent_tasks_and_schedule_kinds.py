"""Add provider-aware integration tokens and agent-task schedules.

Revision ID: agent_tasks_001
Revises: email_phase4_001
Create Date: 2026-04-09 10:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "agent_tasks_001"
down_revision: str | None = "email_phase4_001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "integration_tokens",
        sa.Column(
            "provider",
            sa.String(length=50),
            nullable=False,
            server_default=sa.text("'openclaw'"),
        ),
    )
    op.create_index(
        "integration_tokens_provider_idx",
        "integration_tokens",
        ["provider"],
        unique=False,
    )

    op.add_column(
        "scheduled_tasks",
        sa.Column(
            "schedule_kind",
            sa.String(length=20),
            nullable=False,
            server_default=sa.text("'pipeline'"),
        ),
    )
    op.add_column(
        "scheduled_tasks",
        sa.Column("agent_task_type", sa.String(length=100), nullable=True),
    )
    op.alter_column("scheduled_tasks", "pipeline_name", existing_type=sa.String(length=100), nullable=True)
    op.create_index(
        "scheduled_tasks_schedule_kind_idx",
        "scheduled_tasks",
        ["schedule_kind"],
        unique=False,
    )
    op.create_index(
        "scheduled_tasks_agent_task_type_idx",
        "scheduled_tasks",
        ["agent_task_type"],
        unique=False,
    )
    op.create_check_constraint(
        "scheduled_tasks_kind_target_check",
        "scheduled_tasks",
        "(schedule_kind = 'pipeline' AND pipeline_name IS NOT NULL AND agent_task_type IS NULL) "
        "OR (schedule_kind = 'agent_task' AND pipeline_name IS NULL AND agent_task_type IS NOT NULL)",
    )

    op.create_table(
        "agent_tasks",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("schedule_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("task_type", sa.String(length=100), nullable=False),
        sa.Column("area", sa.String(length=50), nullable=True),
        sa.Column("required_scope", sa.String(length=100), nullable=False),
        sa.Column(
            "status",
            sa.String(length=20),
            nullable=False,
            server_default=sa.text("'claimed'"),
        ),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("result", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("claimed_by_token_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "attempt_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("1"),
        ),
        sa.Column(
            "max_attempts",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("3"),
        ),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["claimed_by_token_id"],
            ["integration_tokens.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["schedule_id"],
            ["scheduled_tasks.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="agent_tasks_pkey"),
    )
    op.create_index("agent_tasks_schedule_id_idx", "agent_tasks", ["schedule_id"], unique=False)
    op.create_index("agent_tasks_user_id_idx", "agent_tasks", ["user_id"], unique=False)
    op.create_index("agent_tasks_task_type_idx", "agent_tasks", ["task_type"], unique=False)
    op.create_index("agent_tasks_area_idx", "agent_tasks", ["area"], unique=False)
    op.create_index("agent_tasks_status_idx", "agent_tasks", ["status"], unique=False)
    op.create_index(
        "agent_tasks_claimed_by_token_id_idx",
        "agent_tasks",
        ["claimed_by_token_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("agent_tasks_claimed_by_token_id_idx", table_name="agent_tasks")
    op.drop_index("agent_tasks_status_idx", table_name="agent_tasks")
    op.drop_index("agent_tasks_area_idx", table_name="agent_tasks")
    op.drop_index("agent_tasks_task_type_idx", table_name="agent_tasks")
    op.drop_index("agent_tasks_user_id_idx", table_name="agent_tasks")
    op.drop_index("agent_tasks_schedule_id_idx", table_name="agent_tasks")
    op.drop_table("agent_tasks")

    op.drop_constraint(
        "scheduled_tasks_kind_target_check",
        "scheduled_tasks",
        type_="check",
    )
    op.drop_index("scheduled_tasks_agent_task_type_idx", table_name="scheduled_tasks")
    op.drop_index("scheduled_tasks_schedule_kind_idx", table_name="scheduled_tasks")
    op.alter_column("scheduled_tasks", "pipeline_name", existing_type=sa.String(length=100), nullable=False)
    op.drop_column("scheduled_tasks", "agent_task_type")
    op.drop_column("scheduled_tasks", "schedule_kind")

    op.drop_index("integration_tokens_provider_idx", table_name="integration_tokens")
    op.drop_column("integration_tokens", "provider")
