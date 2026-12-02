import logging
from typing import Any, Literal

from fastapi import HTTPException, status

from app.core import get_settings

logger = logging.getLogger(__name__)
s = get_settings()

PermissionBlob = dict[str, Any]

RESOURCE_PLATFORM = "platform"
RESOURCE_SCHEMA = "schema"
RESOURCE_TABLE = "table"

WILDCARD = s.SCOPE_WILDCARD


# --------------------------------------------------
# Permission Evaluation
# --------------------------------------------------


def _action_matches(granted: str, required: str) -> bool:
    return granted == required or granted == WILDCARD


def _scope_matches(granted: str, required: str | None) -> bool:
    if granted == WILDCARD:
        return True

    if required is None:
        return False

    if granted == required:
        return True

    return required.startswith(f"{granted}.")


def _has_action(actions: list[str], required: str) -> bool:
    return any(_action_matches(a, required) for a in actions)


def has_permission(
    permissions: PermissionBlob,
    resource_type: str,
    scope: str | None,
    action: str,
) -> bool:
    """
    Core authorization check.

    Example:
        has_permission(perms, "table", "reference.states", "table:update")
    """

    # 1. Platform-level override
    platform_actions = permissions.get(RESOURCE_PLATFORM, [])

    if _has_action(platform_actions, WILDCARD):
        return True

    if _has_action(platform_actions, action):
        return True

    # 2. Direct match
    scoped = permissions.get(resource_type, {})

    for granted_scope, actions in scoped.items():
        if _scope_matches(granted_scope, scope) and _has_action(actions, action):
            return True

    # 3. Schema → table inheritance
    if resource_type == RESOURCE_TABLE and scope:
        schema_perms = permissions.get(RESOURCE_SCHEMA, {})

        for granted_schema, actions in schema_perms.items():
            if _scope_matches(granted_schema, scope) and _has_action(actions, action):
                return True

    return False


def require_permission_or_403(
    permissions: PermissionBlob,
    resource_type: str,
    scope: str | None,
    action: str,
):
    """
    Enforce permission in routes / services.
    """
    if not has_permission(permissions, resource_type, scope, action):
        raise HTTPException(
            status_code=403,
            detail={
                "message": "Forbidden",
                "required": {
                    "resource": resource_type,
                    "scope": scope,
                    "action": action,
                },
            },
        )
    else:
        logger.debug(f"Permissions accepted for action: {action} on {scope}")


# TODO: Return a better attribute than None for everything is authorized
def resolve_authorized_schemas(
    permissions: dict,
    action: str,
    resources: list[str] | None = None,
) -> list[str] | Literal["*"]:
    """Returns WILDCARD = unrestricted, [] = nothing, else the schemas to filter on."""
    # Get set of authorized schemas
    platform = permissions.get(RESOURCE_PLATFORM, [])
    unrestricted = _has_action(platform, action)  # also covers platform "*"

    authorized = set()
    for schema, actions in permissions.get(RESOURCE_SCHEMA, {}).items():
        if _has_action(actions, action):
            if schema == WILDCARD:
                unrestricted = True
            authorized.add(schema)

    if not resources:
        return WILDCARD if unrestricted else sorted(authorized)

    if not unrestricted:
        denied = sorted(set(resources) - authorized)
        if denied:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"message": "Forbidden", "schemas": denied},
            )
    return sorted(set(resources))
