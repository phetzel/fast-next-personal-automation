# External Agent Tasks

This document is the contract for machine agents that poll the app for scheduled work.

## Model

- The app owns schedule cadence in `/schedules`.
- External agents do not receive push callbacks from the app.
- Agents poll for due work with a scoped integration token.
- Claimed runtime tasks are short-lived leased work items.
- The app remains the system of record for jobs and all persistent state changes.

Current provider in UI: `openclaw`

Current supported task types:

- `jobs.search`
- `jobs.analyze`

## Auth

Send the integration token as:

```http
X-Integration-Token: oct_...
```

Relevant scopes:

- `jobs:search` for `jobs.search`
- `jobs:analyze` for `jobs.analyze`

## Discovery

The schedules UI uses this route to render available machine task types:

```http
GET /api/v1/integrations/agents/task-types
```

Example response shape:

```json
{
  "task_types": [
    {
      "task_type": "jobs.search",
      "description": "Run an external jobs search and ingest discovered listings",
      "area": "jobs",
      "tags": ["jobs", "search", "external"],
      "required_scope": "jobs:search",
      "allowed_providers": ["openclaw"],
      "schedule_input_schema": {"type": "object", "properties": {}},
      "payload_schema": {"type": "object", "properties": {}},
      "result_schema": {"type": "object", "properties": {}}
    }
  ],
  "total": 2
}
```

## Claim Loop

Agents should poll:

```http
POST /api/v1/integrations/agents/tasks/claim
```

Request body:

```json
{
  "areas": ["jobs"],
  "task_types": ["jobs.search", "jobs.analyze"],
  "limit": 1
}
```

Notes:

- `areas` and `task_types` are optional filters.
- `limit` defaults to `1`.
- The app only returns tasks compatible with the token provider and scopes.
- A claim creates or reclaims a runtime `agent_task`.
- Default lease is 30 minutes.
- Expired retryable tasks can be reclaimed.

Example response shape:

```json
{
  "tasks": [
    {
      "id": "task-runtime-id",
      "schedule_id": "schedule-id",
      "user_id": "user-id",
      "task_type": "jobs.search",
      "area": "jobs",
      "required_scope": "jobs:search",
      "status": "claimed",
      "payload": {
        "search_terms": "backend engineer remote",
        "profile_id": null,
        "max_results": 25,
        "search_options": null
      },
      "result": null,
      "claimed_by_token_id": "integration-token-id",
      "lease_expires_at": "2026-04-09T19:00:00Z",
      "attempt_count": 1,
      "max_attempts": 3,
      "last_error": null,
      "completed_at": null,
      "created_at": "2026-04-09T18:30:00Z",
      "updated_at": null
    }
  ],
  "total": 1
}
```

If no work is due:

```json
{
  "tasks": [],
  "total": 0
}
```

## Heartbeat

If task execution may run for a while, extend the lease:

```http
POST /api/v1/integrations/agents/tasks/{task_id}/heartbeat
```

No request body is required.

The token that claimed the task must be the one sending the heartbeat.

## Complete

When execution succeeds:

```http
POST /api/v1/integrations/agents/tasks/{task_id}/complete
```

Request body:

```json
{
  "result": {}
}
```

### `jobs.search` result

```json
{
  "result": {
    "jobs": [
      {
        "title": "Backend Engineer",
        "company": "Example Co",
        "job_url": "https://jobs.example.com/backend-engineer",
        "location": "Remote",
        "description": "Build APIs",
        "salary_range": "$150k-$180k",
        "source": "linkedin",
        "relevance_score": 8.7,
        "reasoning": "Strong backend and FastAPI match",
        "date_posted": "2026-04-09T00:00:00Z",
        "is_remote": true,
        "job_type": "full-time",
        "company_url": "https://example.com"
      }
    ],
    "search_metadata": {
      "provider_search_id": "abc123"
    }
  }
}
```

The backend will ingest and dedupe jobs through the normal job ingestion service.

### `jobs.analyze` result

```json
{
  "result": {
    "jobs": [
      {
        "job_id": "existing-job-id",
        "description": "Full application page text",
        "application_type": "ats",
        "application_url": "https://boards.example.com/apply/123",
        "requires_cover_letter": true,
        "cover_letter_requested": true,
        "requires_resume": true,
        "detected_fields": {"work_authorization": true},
        "screening_questions": [{"label": "Why this company?"}],
        "ats_family": "greenhouse",
        "analysis_source": "openclaw",
        "analyzed_at": "2026-04-09T18:45:00Z",
        "error": null
      }
    ]
  }
}
```

Per-item failures should be returned inline using `error` rather than failing the whole task when partial success is still useful.

## Fail

If execution fails:

```http
POST /api/v1/integrations/agents/tasks/{task_id}/fail
```

Request body:

```json
{
  "error": "Timed out loading application page",
  "retryable": true,
  "details": {
    "job_url": "https://boards.example.com/apply/123"
  }
}
```

Notes:

- Retryable failures become `retryable` until the task reaches `max_attempts`.
- Non-retryable failures become `failed`.
- Claims cannot be updated after the lease expires or after another token reclaims the task.

## Suggested Agent Loop

1. Poll `POST /integrations/agents/tasks/claim`.
2. If `total == 0`, sleep and retry later.
3. Start periodic heartbeats for long-running work.
4. Execute the claimed `task_type`.
5. On success, call `complete`.
6. On recoverable failure, call `fail` with `retryable=true`.
7. On terminal failure, call `fail` with `retryable=false`.

## Operational Notes

- Keep polling frequency shorter than the shortest configured schedule interval.
- Use one token per user/environment.
- Scope tokens minimally.
- Treat the task payload as the source of truth for that execution attempt.
- Do not mutate jobs directly unless you are intentionally using the direct OpenClaw routes for ingest/analyze/prep/apply.
