"""Cut over scheduled email syncs to email triage.

Revision ID: email_triage_cutover_001
Revises: agent_tasks_001
Create Date: 2026-04-10 19:00:00.000000
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "email_triage_cutover_001"
down_revision: str | None = "agent_tasks_001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        UPDATE scheduled_tasks
        SET
            pipeline_name = 'email_triage',
            name = CASE
                WHEN name IN ('Email job sync', 'Job alert email sync') THEN 'Inbox triage'
                ELSE name
            END,
            description = CASE
                WHEN description IN (
                    'Default Gmail sync created when you connect email.',
                    'Fetch Gmail job-alert emails and extract job records.'
                ) THEN 'Classify recent inbox messages and route job or finance items.'
                ELSE description
            END,
            color = CASE
                WHEN color = 'sky' THEN 'amber'
                ELSE color
            END,
            input_params = CASE
                WHEN input_params IS NULL THEN NULL
                ELSE jsonb_strip_nulls(
                    jsonb_build_object(
                        'source_id', input_params->'source_id',
                        'force_full_run', input_params->'force_full_sync',
                        'lookback_hours', input_params->'lookback_hours',
                        'limit_per_source', input_params->'limit_per_source'
                    )
                )
            END
        WHERE schedule_kind = 'pipeline'
          AND pipeline_name = 'email_sync_jobs'
        """
    )


def downgrade() -> None:
    op.execute(
        """
        UPDATE scheduled_tasks
        SET
            pipeline_name = 'email_sync_jobs',
            name = 'Email job sync',
            description = 'Default Gmail sync created when you connect email.',
            color = 'sky',
            input_params = CASE
                WHEN input_params IS NULL THEN NULL
                ELSE jsonb_strip_nulls(
                    jsonb_build_object(
                        'source_id', input_params->'source_id',
                        'force_full_sync', input_params->'force_full_run'
                    )
                )
            END
        WHERE schedule_kind = 'pipeline'
          AND pipeline_name = 'email_triage'
          AND name = 'Inbox triage'
          AND description = 'Classify recent inbox messages and route job or finance items.'
        """
    )
