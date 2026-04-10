"""API dependencies.

Dependency injection factories for services, repositories, and authentication.
"""
# ruff: noqa: I001, E402 - Imports structured for Jinja2 template conditionals

from typing import Annotated

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer

from app.core.config import settings
from app.db.session import get_db_session
from sqlalchemy.ext.asyncio import AsyncSession

DBSession = Annotated[AsyncSession, Depends(get_db_session)]
from fastapi import Request

from app.clients.redis import RedisClient


async def get_redis(request: Request) -> RedisClient:
    """Get Redis client from lifespan state."""
    return request.state.redis


Redis = Annotated[RedisClient, Depends(get_redis)]


# === Service Dependencies ===

from app.services.user import UserService
from app.services.session import SessionService
from app.services.webhook import WebhookService
from app.services.conversation import ConversationService
from app.services.pipeline_run import PipelineRunService
from app.services.job import JobService
from app.services.job_profile import JobProfileService
from app.services.resume import ResumeService
from app.services.story import StoryService
from app.services.project import ProjectService
from app.services.email import EmailService
from app.services.scheduled_task import ScheduledTaskService
from app.services.agent_task import AgentTaskService
from app.services.integration_token import IntegrationTokenService


def get_user_service(db: DBSession) -> UserService:
    """Create UserService instance with database session."""
    return UserService(db)


def get_session_service(db: DBSession) -> SessionService:
    """Create SessionService instance with database session."""
    return SessionService(db)


UserSvc = Annotated[UserService, Depends(get_user_service)]
SessionSvc = Annotated[SessionService, Depends(get_session_service)]


def get_webhook_service(db: DBSession) -> WebhookService:
    """Create WebhookService instance with database session."""
    return WebhookService(db)


WebhookSvc = Annotated[WebhookService, Depends(get_webhook_service)]


def get_conversation_service(db: DBSession) -> ConversationService:
    """Create ConversationService instance with database session."""
    return ConversationService(db)


ConversationSvc = Annotated[ConversationService, Depends(get_conversation_service)]


def get_pipeline_run_service(db: DBSession) -> PipelineRunService:
    """Create PipelineRunService instance with database session."""
    return PipelineRunService(db)


PipelineRunSvc = Annotated[PipelineRunService, Depends(get_pipeline_run_service)]


def get_job_service(db: DBSession) -> JobService:
    """Create JobService instance with database session."""
    return JobService(db)


JobSvc = Annotated[JobService, Depends(get_job_service)]


def get_job_profile_service(db: DBSession) -> JobProfileService:
    """Create JobProfileService instance with database session."""
    return JobProfileService(db)


JobProfileSvc = Annotated[JobProfileService, Depends(get_job_profile_service)]


def get_resume_service(db: DBSession) -> ResumeService:
    """Create ResumeService instance with database session."""
    return ResumeService(db)


ResumeSvc = Annotated[ResumeService, Depends(get_resume_service)]


def get_story_service(db: DBSession) -> StoryService:
    """Create StoryService instance with database session."""
    return StoryService(db)


StorySvc = Annotated[StoryService, Depends(get_story_service)]


def get_project_service(db: DBSession) -> ProjectService:
    """Create ProjectService instance with database session."""
    return ProjectService(db)


ProjectSvc = Annotated[ProjectService, Depends(get_project_service)]


def get_email_service(db: DBSession) -> EmailService:
    """Create EmailService instance with database session."""
    return EmailService(db)


EmailSvc = Annotated[EmailService, Depends(get_email_service)]


def get_scheduled_task_service(db: DBSession) -> ScheduledTaskService:
    """Create ScheduledTaskService instance with database session."""
    return ScheduledTaskService(db)


ScheduledTaskSvc = Annotated[ScheduledTaskService, Depends(get_scheduled_task_service)]


def get_agent_task_service(db: DBSession) -> AgentTaskService:
    """Create AgentTaskService instance with database session."""
    return AgentTaskService(db)


AgentTaskSvc = Annotated[AgentTaskService, Depends(get_agent_task_service)]


def get_integration_token_service(db: DBSession) -> IntegrationTokenService:
    """Create IntegrationTokenService instance with database session."""
    return IntegrationTokenService(db)


IntegrationTokenSvc = Annotated[IntegrationTokenService, Depends(get_integration_token_service)]


from app.services.finance_service import FinanceService


def get_finance_service(db: DBSession) -> FinanceService:
    """Create FinanceService instance with database session."""
    return FinanceService(db)


FinanceSvc = Annotated[FinanceService, Depends(get_finance_service)]

# === Authentication Dependencies ===

from app.core.exceptions import AuthenticationError, AuthorizationError
from app.db.models.integration_token import IntegrationProvider, IntegrationScope, IntegrationToken
from app.db.models.user import User, UserRole

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/login")


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    user_service: UserSvc,
) -> User:
    """Get current authenticated user from JWT token.

    Returns the full User object including role information.

    Raises:
        AuthenticationError: If token is invalid or user not found.
    """
    from uuid import UUID

    from app.core.security import verify_token

    payload = verify_token(token)
    if payload is None:
        raise AuthenticationError(message="Invalid or expired token")

    # Ensure this is an access token, not a refresh token
    if payload.get("type") != "access":
        raise AuthenticationError(message="Invalid token type")

    user_id = payload.get("sub")
    if user_id is None:
        raise AuthenticationError(message="Invalid token payload")

    user = await user_service.get_by_id(UUID(user_id))
    if not user.is_active:
        raise AuthenticationError(message="User account is disabled")

    return user


class RoleChecker:
    """Dependency class for role-based access control.

    Usage:
        # Require admin role
        @router.get("/admin-only")
        async def admin_endpoint(
            user: Annotated[User, Depends(RoleChecker(UserRole.ADMIN))]
        ):
            ...

        # Require any authenticated user
        @router.get("/users")
        async def users_endpoint(
            user: Annotated[User, Depends(get_current_user)]
        ):
            ...
    """

    def __init__(self, required_role: UserRole) -> None:
        self.required_role = required_role

    async def __call__(
        self,
        user: Annotated[User, Depends(get_current_user)],
    ) -> User:
        """Check if user has the required role.

        Raises:
            AuthorizationError: If user doesn't have the required role.
        """
        if not user.has_role(self.required_role):
            raise AuthorizationError(
                message=f"Role '{self.required_role.value}' required for this action"
            )
        return user


async def get_current_active_superuser(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """Get current user and verify they are a superuser.

    Raises:
        AuthorizationError: If user is not a superuser.
    """
    if not current_user.is_superuser:
        raise AuthorizationError(message="Superuser privileges required")
    return current_user


# Type aliases for dependency injection
CurrentUser = Annotated[User, Depends(get_current_user)]
CurrentSuperuser = Annotated[User, Depends(get_current_active_superuser)]
CurrentAdmin = Annotated[User, Depends(RoleChecker(UserRole.ADMIN))]


# WebSocket authentication dependency
from fastapi import WebSocket, Query


async def get_current_user_ws(
    websocket: WebSocket,
    token: str = Query(None, alias="token"),
) -> User:
    """Get current user from WebSocket JWT token.

    Token should be passed as a query parameter: ws://...?token=<jwt>

    Raises:
        AuthenticationError: If token is invalid or user not found.
    """
    from uuid import UUID

    from app.core.security import verify_token

    if not token:
        await websocket.close(code=4001, reason="Missing authentication token")
        raise AuthenticationError(message="Missing authentication token")

    payload = verify_token(token)
    if payload is None:
        await websocket.close(code=4001, reason="Invalid or expired token")
        raise AuthenticationError(message="Invalid or expired token")

    if payload.get("type") != "access":
        await websocket.close(code=4001, reason="Invalid token type")
        raise AuthenticationError(message="Invalid token type")

    user_id = payload.get("sub")
    if user_id is None:
        await websocket.close(code=4001, reason="Invalid token payload")
        raise AuthenticationError(message="Invalid token payload")

    from app.db.session import get_db_context

    async with get_db_context() as db:
        user_service = UserService(db)
        user = await user_service.get_by_id(UUID(user_id))

    if not user.is_active:
        await websocket.close(code=4001, reason="User account is disabled")
        raise AuthenticationError(message="User account is disabled")

    return user


async def get_optional_user_ws(
    websocket: WebSocket,
    token: str = Query(None, alias="token"),
) -> User | None:
    """Get current user from WebSocket JWT token, or None if not authenticated.

    Token should be passed as a query parameter: ws://...?token=<jwt>
    If no token or invalid token, returns None instead of raising an error.
    This allows WebSocket endpoints to work for both authenticated and anonymous users.
    """
    from uuid import UUID

    from app.core.security import verify_token

    if not token:
        return None

    payload = verify_token(token)
    if payload is None:
        return None

    if payload.get("type") != "access":
        return None

    user_id = payload.get("sub")
    if user_id is None:
        return None

    try:
        from app.db.session import get_db_context

        async with get_db_context() as db:
            user_service = UserService(db)
            user = await user_service.get_by_id(UUID(user_id))

        if not user.is_active:
            return None

        return user
    except Exception:
        return None


OptionalUserWS = Annotated[User | None, Depends(get_optional_user_ws)]


import secrets

from fastapi.security import APIKeyHeader


api_key_header = APIKeyHeader(name=settings.API_KEY_HEADER, auto_error=False)


async def verify_api_key(
    api_key: Annotated[str | None, Depends(api_key_header)],
) -> str:
    """Verify API key from header.

    Uses constant-time comparison to prevent timing attacks.

    Raises:
        AuthenticationError: If API key is missing.
        AuthorizationError: If API key is invalid.
    """
    if api_key is None:
        raise AuthenticationError(message="API Key header missing")
    if not secrets.compare_digest(api_key, settings.API_KEY):
        raise AuthorizationError(message="Invalid API Key")
    return api_key


ValidAPIKey = Annotated[str, Depends(verify_api_key)]


openclaw_token_header = APIKeyHeader(name="X-Integration-Token", auto_error=False)


def require_integration_token(
    *,
    provider: IntegrationProvider | None = None,
    required_scope: IntegrationScope | None = None,
):
    """Create a dependency that validates an integration token."""

    async def _verify_integration_token(
        token: Annotated[str | None, Depends(openclaw_token_header)],
        integration_token_service: IntegrationTokenSvc,
    ):
        if token is None:
            raise AuthenticationError(message="Integration token header missing")
        return await integration_token_service.verify_token(
            token,
            provider=provider.value if provider is not None else None,
            required_scope=required_scope.value if required_scope is not None else None,
        )

    return _verify_integration_token


verify_integration_token = require_integration_token()
verify_openclaw_token = require_integration_token(
    provider=IntegrationProvider.OPENCLAW,
    required_scope=IntegrationScope.JOBS_INGEST,
)
verify_openclaw_search_token = require_integration_token(
    provider=IntegrationProvider.OPENCLAW,
    required_scope=IntegrationScope.JOBS_SEARCH,
)
verify_openclaw_analyze_token = require_integration_token(
    provider=IntegrationProvider.OPENCLAW,
    required_scope=IntegrationScope.JOBS_ANALYZE,
)
verify_openclaw_prep_token = require_integration_token(
    provider=IntegrationProvider.OPENCLAW,
    required_scope=IntegrationScope.JOBS_PREP,
)
verify_openclaw_apply_token = require_integration_token(
    provider=IntegrationProvider.OPENCLAW,
    required_scope=IntegrationScope.JOBS_APPLY,
)

IntegrationTokenDep = Annotated[IntegrationToken, Depends(verify_integration_token)]
OpenClawToken = Annotated[IntegrationToken, Depends(verify_openclaw_token)]
OpenClawSearchToken = Annotated[IntegrationToken, Depends(verify_openclaw_search_token)]
OpenClawAnalyzeToken = Annotated[IntegrationToken, Depends(verify_openclaw_analyze_token)]
OpenClawPrepToken = Annotated[IntegrationToken, Depends(verify_openclaw_prep_token)]
OpenClawApplyToken = Annotated[IntegrationToken, Depends(verify_openclaw_apply_token)]
