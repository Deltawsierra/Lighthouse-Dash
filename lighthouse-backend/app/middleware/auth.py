# api/v1/middleware/auth_middleware.py
import logging
from datetime import UTC, datetime

from fastapi import HTTPException, Request
from jwt import PyJWTError
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.core.auth.entra import validate_and_decode_jwt
from app.core.auth.get_token import _get_jwt_token
from app.core.auth.permissions import fetch_permissions

PUBLIC_ROUTES = ("/health", "/docs", "/openapi.json")
logger = logging.getLogger(__name__)


class AuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        # Skip middleware for public endpoints
        if path in PUBLIC_ROUTES:
            return await call_next(request)
        try:
            # Extract + validate JWT (IDENTITY ONLY)
            token = _get_jwt_token(request)

            if not token:
                return self._unauthorized("Authentication token required")
            try:
                claims = validate_and_decode_jwt(token)
            except PyJWTError as e:
                logger.warning("JWT validation failed: %s", e)
                return self._unauthorized("Invalid token")
            user_id = claims.get("oid")
            if not user_id:
                logger.warning("Missing oid in token claims")
                return self._unauthorized("Invalid token claims")

            groups = claims.get("groups") or []
            if not isinstance(groups, list):
                logger.warning("Groups claim is not a list: %s", groups)
                return self._unauthorized("Invalid token claims")

            if not groups:
                return self._forbidden("User is not part of any authorized groups")

            # Fetch permissions (Databricks M2M + cache)
            try:
                permissions = await fetch_permissions(request, user_id, groups)
            except Exception:
                logger.exception("Failed to fetch permissions for user %s", user_id)

                # 🔑 Important design decision:
                # either fail closed OR allow limited access
                # This is the safer default:
                return JSONResponse(
                    status_code=503,
                    content={"detail": "Authorization service unavailable"},
                )

            # Hydrate request user context
            request.state.user = {
                "id": user_id,
                "username": claims.get("unique_name"),
                "display_name": claims.get("name"),
                "email": claims.get("upn"),
                "groups": groups,
                "permissions": permissions,
                "loaded_at": datetime.now(UTC),
            }

            # Continue request
            response = await call_next(request)
            return response

        except HTTPException as e:
            # Already structured → pass through cleanly
            return JSONResponse(status_code=e.status_code, content={"detail": e.detail})

        except Exception:
            # Catch-all protection (prevents leaking stack traces)
            logger.exception("Unhandled error in AuthMiddleware")
            return JSONResponse(
                status_code=500,
                content={"detail": "Internal server error"},
            )

    # Helpers
    def _unauthorized(self, message: str):
        return JSONResponse(
            status_code=401,
            content={"detail": message},
            headers={"WWW-Authenticate": "Bearer"},
        )

    def _forbidden(self, message: str):
        return JSONResponse(
            status_code=403,
            content={"detail": message},
        )
