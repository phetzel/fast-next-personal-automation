"""Scheduled task API schemas.

Pydantic models for calendar-based pipeline scheduling.
"""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.db.models.scheduled_task import ScheduleKind

# Valid event colors (matching Origin UI calendar)
EventColor = str  # "sky", "amber", "violet", "rose", "emerald", "orange"


class ScheduledTaskBase(BaseModel):
    """Base schema for scheduled tasks."""

    name: str = Field(..., min_length=1, max_length=255, description="Task display name")
    description: str | None = Field(None, description="Optional task description")
    schedule_kind: str = Field(
        default=ScheduleKind.PIPELINE.value,
        description="Kind of scheduled work (pipeline or agent_task)",
    )
    pipeline_name: str | None = Field(
        None,
        min_length=1,
        max_length=100,
        description="Name of the pipeline to execute for pipeline schedules",
    )
    agent_task_type: str | None = Field(
        None,
        min_length=1,
        max_length=100,
        description="External agent task type to claim for agent-task schedules",
    )
    cron_expression: str = Field(
        ...,
        min_length=9,  # Minimum valid cron: "* * * * *"
        max_length=100,
        description="Cron expression (e.g., '0 9 * * 1' for every Monday at 9am)",
    )
    timezone: str = Field(
        default="UTC",
        max_length=50,
        description="Timezone for the cron schedule",
    )
    enabled: bool = Field(default=True, description="Whether the schedule is active")
    input_params: dict[str, Any] | None = Field(
        None, description="Input parameters for the pipeline"
    )
    color: EventColor | None = Field(
        None,
        description="Color for calendar display (sky, amber, violet, rose, emerald, orange)",
    )

    @model_validator(mode="after")
    def validate_target(self):
        """Ensure schedule kind points to exactly one target."""
        if self.schedule_kind == ScheduleKind.PIPELINE.value:
            if not self.pipeline_name:
                raise ValueError("pipeline_name is required for pipeline schedules")
            if self.agent_task_type is not None:
                raise ValueError("agent_task_type must be null for pipeline schedules")
        elif self.schedule_kind == ScheduleKind.AGENT_TASK.value:
            if not self.agent_task_type:
                raise ValueError("agent_task_type is required for agent task schedules")
            if self.pipeline_name is not None:
                raise ValueError("pipeline_name must be null for agent task schedules")
        else:
            raise ValueError(f"Unsupported schedule kind: {self.schedule_kind}")
        return self


class ScheduledTaskCreate(ScheduledTaskBase):
    """Schema for creating a scheduled task."""

    pass


class ScheduledTaskUpdate(BaseModel):
    """Schema for updating a scheduled task."""

    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    schedule_kind: str | None = Field(None, description="pipeline or agent_task")
    pipeline_name: str | None = Field(None, min_length=1, max_length=100)
    agent_task_type: str | None = Field(None, min_length=1, max_length=100)
    cron_expression: str | None = Field(None, min_length=9, max_length=100)
    timezone: str | None = Field(None, max_length=50)
    enabled: bool | None = None
    input_params: dict[str, Any] | None = None
    color: EventColor | None = None


class ScheduledTaskResponse(ScheduledTaskBase):
    """Schema for scheduled task API responses."""

    id: UUID = Field(..., description="Unique task identifier")
    user_id: UUID = Field(..., description="Owner user ID")
    next_run_at: datetime | None = Field(None, description="Next scheduled execution time")
    last_run_at: datetime | None = Field(None, description="Last execution time")
    created_at: datetime = Field(..., description="When the task was created")
    updated_at: datetime | None = Field(None, description="When the task was last updated")

    model_config = ConfigDict(from_attributes=True)


class ScheduledTaskListResponse(BaseModel):
    """Response containing list of scheduled tasks with pagination."""

    tasks: list[ScheduledTaskResponse] = Field(..., description="List of scheduled tasks")
    total: int = Field(..., description="Total number of tasks matching filters")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Number of items per page")
    has_more: bool = Field(..., description="Whether there are more pages")


class CalendarOccurrence(BaseModel):
    """A single calendar occurrence (computed from cron expression)."""

    id: str = Field(..., description="Occurrence ID (task_id + timestamp)")
    task_id: UUID = Field(..., description="Source scheduled task ID")
    title: str = Field(..., description="Task name")
    description: str | None = Field(None, description="Task description")
    event_kind: str = Field(default="scheduled_task", description="Event kind")
    schedule_kind: str = Field(..., description="Schedule kind")
    pipeline_name: str | None = Field(None, description="Pipeline to execute, if any")
    agent_task_type: str | None = Field(None, description="Agent task type to claim, if any")
    start: datetime = Field(..., description="Occurrence start time")
    end: datetime = Field(..., description="Occurrence end time (start + 1 hour)")
    all_day: bool = Field(default=False, description="Whether it's an all-day event")
    color: EventColor | None = Field(None, description="Calendar event color")
    cron_expression: str = Field(..., description="Cron expression for reference")
    enabled: bool = Field(..., description="Whether the schedule is enabled")


class CalendarOccurrencesRequest(BaseModel):
    """Request parameters for getting calendar occurrences."""

    start_date: datetime = Field(..., description="Start of date range")
    end_date: datetime = Field(..., description="End of date range")
    pipeline_name: str | None = Field(None, description="Filter by pipeline name")
    enabled_only: bool = Field(default=True, description="Only return enabled schedules")


class CalendarOccurrencesResponse(BaseModel):
    """Response containing calendar occurrences for a date range."""

    occurrences: list[CalendarOccurrence] = Field(
        ..., description="List of computed calendar occurrences"
    )
    start_date: datetime = Field(..., description="Start of requested date range")
    end_date: datetime = Field(..., description="End of requested date range")


class CalendarRunEvent(BaseModel):
    """A single past pipeline run formatted as a calendar event."""

    id: str = Field(..., description="Event ID (run_{run_id})")
    event_kind: str = Field(..., description="pipeline_run or agent_task")
    run_id: str | None = Field(None, description="Pipeline run UUID")
    agent_task_id: str | None = Field(None, description="Agent task UUID")
    title: str = Field(..., description="Display title (pipeline name + status)")
    pipeline_name: str | None = Field(None, description="Pipeline name")
    agent_task_type: str | None = Field(None, description="Agent task type")
    start: datetime = Field(..., description="Run start time")
    end: datetime = Field(..., description="Run end time (or start + estimated duration)")
    all_day: bool = Field(default=False)
    color: EventColor | None = Field(None, description="Task color if linked, else null")
    status: str = Field(..., description="Run status: success, error, running, etc.")
    trigger_type: str = Field(..., description="How the run was triggered")
    scheduled_task_id: str | None = Field(None, description="Linked scheduled task ID if any")
    duration_ms: int | None = Field(None, description="Run duration in milliseconds")


class CalendarRunsResponse(BaseModel):
    """Response containing past pipeline runs as calendar events."""

    events: list[CalendarRunEvent] = Field(..., description="Past runs as calendar events")
    start_date: datetime = Field(..., description="Start of requested date range")
    end_date: datetime = Field(..., description="End of requested date range")


class SystemTask(BaseModel):
    """A hardcoded system cron task (not user-manageable)."""

    id: str = Field(..., description="Stable identifier for the system task")
    name: str = Field(..., description="Display name")
    description: str = Field(..., description="What this task does")
    cron_expression: str = Field(..., description="Cron schedule (UTC)")
    timezone: str = Field(default="UTC")
    is_system: bool = Field(default=True)
    last_run_at: datetime | None = Field(None, description="Last known execution time")
    next_run_at: datetime | None = Field(None, description="Next scheduled execution time")


class SystemTasksResponse(BaseModel):
    """Response containing system (hardcoded) cron tasks."""

    tasks: list[SystemTask] = Field(..., description="System cron tasks")
