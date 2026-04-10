"""Built-in external agent task definitions."""

from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar
from uuid import UUID

from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent_tasks.base import AgentTaskDefinition
from app.agent_tasks.registry import register_agent_task
from app.db.models.agent_task import AgentTask
from app.db.models.integration_token import IntegrationProvider, IntegrationScope, IntegrationToken
from app.db.models.scheduled_task import ScheduledTask
from app.repositories import job_repo
from app.schemas.job_data import RawJob
from app.services.job import JobService


class JobsSearchScheduleInput(BaseModel):
    """Recurring configuration for external jobs search."""

    search_terms: str = Field(..., min_length=1, max_length=500)
    profile_id: UUID | None = None
    max_results: int = Field(default=25, ge=1, le=100)
    search_options: dict[str, Any] | None = None


class JobsSearchPayload(BaseModel):
    """Claim-time payload for an external jobs search task."""

    search_terms: str
    profile_id: UUID | None = None
    max_results: int
    search_options: dict[str, Any] | None = None


class DiscoveredJobResult(BaseModel):
    """A single discovered job returned by an external search agent."""

    title: str = Field(..., min_length=1, max_length=500)
    company: str = Field(..., min_length=1, max_length=255)
    job_url: str = Field(..., min_length=1, max_length=2048)
    location: str | None = Field(default=None, max_length=255)
    description: str | None = None
    salary_range: str | None = Field(default=None, max_length=100)
    source: str | None = Field(default=None, max_length=50)
    relevance_score: float | None = Field(default=None, ge=0.0, le=10.0)
    reasoning: str | None = Field(default=None, max_length=4000)
    date_posted: datetime | None = None
    is_remote: bool | None = None
    job_type: str | None = Field(default=None, max_length=50)
    company_url: str | None = Field(default=None, max_length=2048)


class JobsSearchResult(BaseModel):
    """Completion payload for an external jobs search task."""

    jobs: list[DiscoveredJobResult] = Field(default_factory=list)
    search_metadata: dict[str, Any] | None = None


class JobsSearchTaskDefinition(
    AgentTaskDefinition[JobsSearchScheduleInput, JobsSearchPayload, JobsSearchResult]
):
    task_type = "jobs.search"
    description = "Run an external jobs search and ingest discovered listings"
    area = "jobs"
    tags: ClassVar[list[str]] = ["jobs", "search", "external"]
    required_scope = IntegrationScope.JOBS_SEARCH.value
    allowed_providers: ClassVar[list[str]] = [IntegrationProvider.OPENCLAW.value]
    schedule_input_model = JobsSearchScheduleInput
    payload_model = JobsSearchPayload
    result_model = JobsSearchResult

    async def build_payload(
        self,
        db: AsyncSession,
        schedule: ScheduledTask,
        schedule_input: JobsSearchScheduleInput,
    ) -> JobsSearchPayload:
        return JobsSearchPayload(**schedule_input.model_dump())

    async def apply_result(
        self,
        db: AsyncSession,
        task: AgentTask,
        result: JobsSearchResult,
        token: IntegrationToken,
    ) -> dict[str, Any]:
        job_service = JobService(db)
        raw_jobs = [
            RawJob(
                title=job.title,
                company=job.company,
                job_url=job.job_url,
                location=job.location,
                description=job.description,
                salary_range=job.salary_range,
                date_posted=job.date_posted,
                source=job.source,
                is_remote=job.is_remote,
                job_type=job.job_type,
                company_url=job.company_url,
            )
            for job in result.jobs
        ]
        external_analysis_by_url = {
            job.job_url: {
                "relevance_score": job.relevance_score,
                "reasoning": job.reasoning,
            }
            for job in result.jobs
            if job.relevance_score is not None
        }
        payload = JobsSearchPayload(**(task.payload or {}))
        ingestion = await job_service.ingest_jobs(
            user_id=task.user_id,
            jobs=raw_jobs,
            ingestion_source="openclaw",
            profile_id=payload.profile_id,
            search_terms=payload.search_terms,
            external_analysis_by_url=external_analysis_by_url,
        )
        return {
            "jobs_received": ingestion.jobs_received,
            "jobs_saved": ingestion.jobs_saved,
            "jobs_updated": ingestion.jobs_updated,
            "jobs_analyzed": ingestion.jobs_analyzed,
            "duplicates_skipped": ingestion.duplicates_skipped,
            "saved_job_ids": [str(job_id) for job_id in ingestion.saved_job_ids],
            "updated_job_ids": [str(job_id) for job_id in ingestion.updated_job_ids],
            "search_metadata": result.search_metadata,
        }


class JobsAnalyzeScheduleInput(BaseModel):
    """Recurring configuration for external application-page analysis."""

    max_jobs_per_run: int = Field(default=10, ge=1, le=50)


class JobsAnalyzePayloadJob(BaseModel):
    """A single job that needs external application-page analysis."""

    job_id: UUID
    title: str
    company: str
    job_url: str
    location: str | None = None
    source: str | None = None
    description: str | None = None
    profile_id: UUID | None = None


class JobsAnalyzePayload(BaseModel):
    """Claim-time payload for external job analysis."""

    jobs: list[JobsAnalyzePayloadJob] = Field(default_factory=list)
    max_jobs_per_run: int


class JobsAnalyzeResultJob(BaseModel):
    """Result for a single analyzed job."""

    job_id: UUID
    description: str | None = None
    application_type: str | None = None
    application_url: str | None = Field(default=None, max_length=2048)
    requires_cover_letter: bool | None = None
    cover_letter_requested: bool | None = None
    requires_resume: bool | None = None
    detected_fields: dict[str, Any] | None = None
    screening_questions: list[dict[str, Any]] | None = None
    ats_family: str | None = Field(default=None, max_length=100)
    analysis_source: str | None = Field(default=None, max_length=50)
    analyzed_at: datetime | None = None
    error: str | None = None


class JobsAnalyzeResult(BaseModel):
    """Completion payload for a jobs-analyze task."""

    jobs: list[JobsAnalyzeResultJob] = Field(default_factory=list)


class JobsAnalyzeTaskDefinition(
    AgentTaskDefinition[JobsAnalyzeScheduleInput, JobsAnalyzePayload, JobsAnalyzeResult]
):
    task_type = "jobs.analyze"
    description = "Visit job application pages and persist explicit analysis"
    area = "jobs"
    tags: ClassVar[list[str]] = ["jobs", "analyze", "external"]
    required_scope = IntegrationScope.JOBS_ANALYZE.value
    allowed_providers: ClassVar[list[str]] = [IntegrationProvider.OPENCLAW.value]
    schedule_input_model = JobsAnalyzeScheduleInput
    payload_model = JobsAnalyzePayload
    result_model = JobsAnalyzeResult

    async def build_payload(
        self,
        db: AsyncSession,
        schedule: ScheduledTask,
        schedule_input: JobsAnalyzeScheduleInput,
    ) -> JobsAnalyzePayload | None:
        jobs = await job_repo.get_jobs_needing_application_analysis(
            db,
            schedule.user_id,
            limit=schedule_input.max_jobs_per_run,
        )
        if not jobs:
            return None

        return JobsAnalyzePayload(
            max_jobs_per_run=schedule_input.max_jobs_per_run,
            jobs=[
                JobsAnalyzePayloadJob(
                    job_id=job.id,
                    title=job.title,
                    company=job.company,
                    job_url=job.job_url,
                    location=job.location,
                    source=job.source,
                    description=job.description,
                    profile_id=job.profile_id,
                )
                for job in jobs
            ],
        )

    async def apply_result(
        self,
        db: AsyncSession,
        task: AgentTask,
        result: JobsAnalyzeResult,
        token: IntegrationToken,
    ) -> dict[str, Any]:
        job_service = JobService(db)
        updated = 0
        failed = 0
        errors: list[dict[str, str]] = []

        for item in result.jobs:
            if item.error:
                failed += 1
                errors.append({"job_id": str(item.job_id), "error": item.error})
                continue

            await job_service.update_application_analysis(
                item.job_id,
                task.user_id,
                description=item.description,
                application_type=item.application_type,
                application_url=item.application_url,
                requires_cover_letter=item.requires_cover_letter,
                cover_letter_requested=item.cover_letter_requested,
                requires_resume=item.requires_resume,
                detected_fields=item.detected_fields,
                screening_questions=item.screening_questions,
                ats_family=item.ats_family,
                analysis_source=item.analysis_source or token.provider,
                analyzed_at=item.analyzed_at,
            )
            updated += 1

        return {
            "jobs_received": len(result.jobs),
            "jobs_updated": updated,
            "jobs_failed": failed,
            "errors": errors,
        }


def register_builtin_agent_tasks() -> None:
    """Register built-in agent task definitions once."""
    if register_builtin_agent_tasks._registered:  # type: ignore[attr-defined]
        return

    register_agent_task(JobsSearchTaskDefinition())
    register_agent_task(JobsAnalyzeTaskDefinition())
    register_builtin_agent_tasks._registered = True  # type: ignore[attr-defined]


register_builtin_agent_tasks._registered = False  # type: ignore[attr-defined]
