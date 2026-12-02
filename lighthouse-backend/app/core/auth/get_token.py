from fastapi import Request

from app.core import get_settings


def get_version() -> str:
    """Return VERSION from Settings (normalized)."""
    settings = get_settings()
    return (settings.VERSION or "").strip().upper()


def _get_jwt_token(request: Request) -> str | None:
    """
    Extract a Bearer token from the Authorization header.

    Expected format:
        Authorization: Bearer <JWT>

    Returns:
        The JWT string if present and well-formed, otherwise None.
    """
    auth_header = request.headers.get("Authorization")
    if not auth_header:
        return None

    # Fast path: exact "Bearer <token>"
    try:
        scheme, token = auth_header.split(" ", 1)
    except ValueError:
        # Header exists but is malformed (no space)
        return None

    if scheme.lower() != "bearer":
        return None

    token = token.strip()
    if not token:
        return None

    return token
