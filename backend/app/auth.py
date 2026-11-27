from dataclasses import dataclass
import logging
from typing import Any

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.db.models import Profile
from app.db.session import get_db
from app.errors import DomainError

logger = logging.getLogger("uvicorn.error")

_bearer_scheme = HTTPBearer(auto_error=False)
_jwks_clients: dict[str, PyJWKClient] = {}


@dataclass(frozen=True)
class AuthenticatedUser:
    id: str
    full_name: str
    role: str
    email: str | None = None


def _get_jwks_client(supabase_url: str) -> PyJWKClient:
    base = supabase_url.rstrip("/")
    if base not in _jwks_clients:
        _jwks_clients[base] = PyJWKClient(f"{base}/auth/v1/.well-known/jwks.json")
    return _jwks_clients[base]


def decode_supabase_token(token: str, settings: Settings) -> dict[str, Any]:
    """Verify a Supabase access token's signature, expiry, and audience."""
    try:
        header = jwt.get_unverified_header(token)
        alg = header.get("alg", "HS256")
        options = {"verify_aud": True}

        if alg.startswith("HS"):
            if not settings.supabase_jwt_secret:
                raise DomainError(401, "unauthenticated", "JWT secret is not configured.")
            payload = jwt.decode(
                token,
                settings.supabase_jwt_secret,
                algorithms=["HS256"],
                audience="authenticated",
                options=options,
            )
        else:
            if not settings.supabase_url:
                raise DomainError(401, "unauthenticated", "Supabase URL is not configured.")
            jwks_client = _get_jwks_client(settings.supabase_url)
            signing_key = jwks_client.get_signing_key_from_jwt(token)
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256", "ES256"],
                audience="authenticated",
                options=options,
            )
    except DomainError:
        raise
    except jwt.ExpiredSignatureError as exc:
        logger.warning("Auth 401: expired token (%s)", exc)
        raise DomainError(401, "unauthenticated", "Access token has expired.") from exc
    except jwt.InvalidTokenError as exc:
        logger.warning("Auth 401: invalid token (%s: %s)", type(exc).__name__, exc)
        raise DomainError(401, "unauthenticated", "Invalid access token.") from exc
    except Exception as exc:
        logger.warning("Auth 401: JWKS/decode error (%s: %s)", type(exc).__name__, exc)
        raise DomainError(401, "unauthenticated", "Could not verify access token.") from exc

    sub = payload.get("sub")
    if not sub or not isinstance(sub, str):
        logger.warning("Auth 401: token missing sub claim")
        raise DomainError(401, "unauthenticated", "Token missing subject claim.")
    return payload


_DEV_TOKEN = "dev-demo-token"


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthenticatedUser:
    if credentials is None or not credentials.credentials:
        logger.warning("Auth 401: missing Authorization Bearer header")
        raise DomainError(401, "unauthenticated", "Authorization bearer token is required.")

    # Dev passthrough: accept a fixed token when configured (never set in production).
    if (
        settings.dev_passthrough_profile_id
        and credentials.credentials == _DEV_TOKEN
    ):
        result = await db.execute(
            select(Profile).where(Profile.id == settings.dev_passthrough_profile_id)
        )
        profile = result.scalar_one_or_none()
        if profile is None:
            raise DomainError(401, "unauthenticated", "Dev passthrough profile not found.")
        # Eagerly read all fields before rollback() expiries them.
        user = AuthenticatedUser(
            id=profile.id,
            full_name=profile.full_name,
            role=profile.role,
            email="dev@override.local",
        )
        await db.rollback()
        return user

    payload = decode_supabase_token(credentials.credentials, settings)
    user_id = str(payload["sub"])

    result = await db.execute(select(Profile).where(Profile.id == user_id))
    profile = result.scalar_one_or_none()
    if profile is None:
        await db.rollback()
        raise DomainError(401, "unauthenticated", "User profile not found.")

    user = AuthenticatedUser(
        id=profile.id,
        full_name=profile.full_name,
        role=profile.role,
        email=payload.get("email"),
    )
    await db.rollback()
    return user


def require_role(*allowed_roles: str):
    async def _guard(user: AuthenticatedUser = Depends(get_current_user)) -> AuthenticatedUser:
        if user.role not in allowed_roles:
            raise DomainError(
                403,
                "forbidden",
                f"Role '{user.role}' is not permitted for this action.",
            )
        return user

    return _guard
