"""Service for integration token management and verification."""

import logging
import secrets
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import (
    AuthenticationError,
    AuthorizationError,
    NotFoundError,
    ValidationError,
)
from app.db.models.integration_token import (
    DEFAULT_OPENCLAW_SCOPES,
    IntegrationProvider,
    IntegrationScope,
    IntegrationToken,
)
from app.repositories import integration_token as integration_token_repo

_OPENCLAW_ALLOWED_SCOPES = {scope.value for scope in IntegrationScope}
_ALLOWED_SCOPES_BY_PROVIDER = {
    IntegrationProvider.OPENCLAW.value: _OPENCLAW_ALLOWED_SCOPES,
}
_DEFAULT_SCOPES_BY_PROVIDER = {
    IntegrationProvider.OPENCLAW.value: list(DEFAULT_OPENCLAW_SCOPES),
}
logger = logging.getLogger(__name__)


class IntegrationTokenService:
    """Business logic for external integration tokens."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_token(
        self,
        *,
        user_id: UUID,
        provider: str,
        name: str,
        scopes: list[str] | None = None,
        expires_at: datetime | None = None,
    ) -> tuple[IntegrationToken, str]:
        """Create a new integration token and return plaintext once."""
        allowed_scopes = _ALLOWED_SCOPES_BY_PROVIDER.get(provider)
        if allowed_scopes is None:
            raise ValidationError(message="Unsupported integration provider")

        requested_scopes = scopes or list(_DEFAULT_SCOPES_BY_PROVIDER[provider])
        invalid_scopes = [scope for scope in requested_scopes if scope not in allowed_scopes]
        if invalid_scopes:
            raise ValidationError(
                message="Invalid integration token scopes requested",
                details={
                    "invalid_scopes": invalid_scopes,
                    "allowed_scopes": sorted(allowed_scopes),
                },
            )

        if expires_at and expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)

        plaintext_token = f"oct_{secrets.token_urlsafe(32)}"
        token_hash = integration_token_repo.hash_token(
            plaintext_token,
            pepper=settings.SECRET_KEY,
        )

        token = await integration_token_repo.create(
            self.db,
            user_id=user_id,
            provider=provider,
            name=name,
            token_hash=token_hash,
            scopes=requested_scopes,
            expires_at=expires_at,
        )
        return token, plaintext_token

    async def create_openclaw_token(
        self,
        *,
        user_id: UUID,
        name: str,
        scopes: list[str] | None = None,
        expires_at: datetime | None = None,
    ) -> tuple[IntegrationToken, str]:
        """Create a new OpenClaw integration token and return plaintext once."""
        return await self.create_token(
            user_id=user_id,
            provider=IntegrationProvider.OPENCLAW.value,
            name=name,
            scopes=scopes,
            expires_at=expires_at,
        )

    async def list_tokens_for_user(
        self,
        user_id: UUID,
        *,
        provider: str | None = None,
    ) -> list[IntegrationToken]:
        """List integration tokens for a user."""
        return await integration_token_repo.list_by_user(self.db, user_id, provider=provider)

    async def revoke_token_for_user(self, token_id: UUID, user_id: UUID) -> IntegrationToken:
        """Revoke one user-owned token."""
        token = await integration_token_repo.get_by_id_and_user(self.db, token_id, user_id)
        if token is None:
            raise NotFoundError(message="Integration token not found")
        return await integration_token_repo.revoke(self.db, token)

    async def verify_token(
        self,
        plaintext_token: str,
        *,
        provider: str | None = None,
        required_scope: str | None = None,
    ) -> IntegrationToken:
        """Validate a plaintext token and optional provider/scope."""
        token_hash = integration_token_repo.hash_token(
            plaintext_token,
            pepper=settings.SECRET_KEY,
        )
        token = await integration_token_repo.get_by_hash(self.db, token_hash)
        if token is None:
            logger.warning(
                "Integration token lookup failed",
                extra={
                    "token_hash_prefix": token_hash[:12],
                    "token_length": len(plaintext_token),
                    "token_has_expected_prefix": plaintext_token.startswith("oct_"),
                    "environment": settings.ENVIRONMENT,
                    "required_scope": required_scope,
                },
            )
            raise AuthenticationError(message="Invalid integration token")

        if not token.is_active:
            raise AuthenticationError(message="Integration token is inactive")

        if provider is not None and token.provider != provider:
            raise AuthorizationError(
                message="Integration token does not match required provider",
                details={"provider": provider},
            )

        if token.expires_at is not None:
            now = datetime.now(UTC)
            expires_at = token.expires_at
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=UTC)
            if expires_at <= now:
                raise AuthenticationError(message="Integration token has expired")

        if required_scope is not None and required_scope not in token.scopes:
            raise AuthorizationError(
                message="Integration token is missing required scope",
                details={"required_scope": required_scope},
            )

        await integration_token_repo.set_last_used_now(self.db, token)
        return token

    async def verify_openclaw_token(
        self,
        plaintext_token: str,
        *,
        required_scope: str = IntegrationScope.JOBS_INGEST.value,
    ) -> IntegrationToken:
        """Validate a plaintext OpenClaw token and required scope."""
        return await self.verify_token(
            plaintext_token,
            provider=IntegrationProvider.OPENCLAW.value,
            required_scope=required_scope,
        )
