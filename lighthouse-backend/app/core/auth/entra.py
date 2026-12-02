# api/v1/middleware/jwt.py
from functools import lru_cache
from typing import Any

import requests
from jose import JWTError, jwt

from app.core import get_settings


class JwtValidationError(Exception):
    pass


@lru_cache(maxsize=1)
def _get_jwks() -> dict:
    """
    Fetch and cache Azure Entra public keys (JWKS).
    """
    settings = get_settings()
    oidc_url = (
        f"https://login.microsoftonline.com/"
        f"{settings.AZURE_TENANT_ID}/.well-known/openid-configuration"
    )

    oidc_resp = requests.get(oidc_url, timeout=10)
    oidc_resp.raise_for_status()
    oidc_config = oidc_resp.json()

    jwks_uri = oidc_config.get("jwks_uri")
    if not jwks_uri:
        raise RuntimeError("JWKS URI not found in OIDC configuration")
    jwks_resp = requests.get(jwks_uri, timeout=10)
    jwks_resp.raise_for_status()

    return jwks_resp.json()


def validate_and_decode_jwt(token: str) -> dict[str, Any]:
    """
    Validate and decode a user JWT issued by Azure Entra ID.

    Returns decoded claims if valid.
    Raises JwtValidationError if invalid.
    """
    settings = get_settings()
    try:
        # 1. Read unverified header to get key id (kid)

        headers = jwt.get_unverified_header(token)
        kid = headers.get("kid")
        if not kid:
            raise JwtValidationError("JWT missing kid header")

        # 2. Find matching signing key
        jwks = _get_jwks()
        key = next((k for k in jwks["keys"] if k["kid"] == kid), None)

        if not key:
            # force refresh in case Azure rotated keys
            _get_jwks.cache_clear()

            jwks = _get_jwks()
            key = next((k for k in jwks["keys"] if k["kid"] == kid), None)

        if not key:
            raise JwtValidationError("Signing key not found")
        claims = jwt.decode(
            token,
            key,
            algorithms=["RS256"],
            audience=f"api://{settings.AZURE_CLIENT_ID}",
            issuer=f"https://sts.windows.net/{settings.AZURE_TENANT_ID}/",
            options={
                "verify_aud": True,
                "verify_iss": True,
                "verify_exp": True,
            },
        )
        return claims

    except JWTError as exc:
        raise JwtValidationError(f"JWT validation failed: {exc}") from exc
