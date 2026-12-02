# api/v1/middleware/permissions.py

import logging
import os
from collections import defaultdict
from typing import Any

import yaml
from cachetools import TTLCache
from fastapi import Request

from app.core.auth.roles_actions import ROLE_ACTIONS
from app.core import get_settings

logger = logging.getLogger(__name__)

# --------------------------------------------------
# Cache
# --------------------------------------------------

_permissions_cache: TTLCache[str, dict] = TTLCache(
    maxsize=10_000,
    ttl=300,
)

PermissionBlob = dict[str, Any]


# --------------------------------------------------
# Dev Sample
# --------------------------------------------------


def _build_dev_sample_permissions() -> PermissionBlob:
    return {
        "platform": ["registry:read"],
        "schema": {
            "*": ["table:list", "table:read", "codeset:list"],
        },
        "table": {
            "*": [
                "table:insert",
                "table:update",
                "table:delete",
            ],
        },
    }


# --------------------------------------------------
# Role → Permission Build
# --------------------------------------------------


def _empty_permissions():
    return {
        "platform": set(),
        "schema": defaultdict(set),
        "table": defaultdict(set),
    }


def _merge_role_permissions(merged, role_permissions):
    merged["platform"].update(role_permissions.get("platform", []))

    for scope, actions in role_permissions.get("schema", {}).items():
        merged["schema"][scope].update(actions)

    for scope, actions in role_permissions.get("table", {}).items():
        merged["table"][scope].update(actions)


def _serialize_permissions(merged) -> PermissionBlob:
    return {
        "platform": sorted(merged["platform"]),
        "schema": {k: sorted(v) for k, v in merged["schema"].items()},
        "table": {k: sorted(v) for k, v in merged["table"].items()},
    }


def _build_permissions_from_roles(roles: set[str]) -> PermissionBlob:
    merged = _empty_permissions()

    for role in roles:
        role_perms = ROLE_ACTIONS.get(role)
        if not role_perms:
            continue

        _merge_role_permissions(merged, role_perms)

    return _serialize_permissions(merged)


# --------------------------------------------------
# Fetch (Main Entry)
# --------------------------------------------------


async def fetch_permissions(request: Request, user_id: str, user_groups: list) -> PermissionBlob:
    """
    Build permissions from:
    Entra groups → roles → role actions
    """

    # ✅ Cache
    if user_id in _permissions_cache:
        return _permissions_cache[user_id]

    settings = get_settings()

    # ✅ Dev fallback
    if settings.VERSION in {"LOCAL"}:
        perms = _build_dev_sample_permissions()
        _permissions_cache[user_id] = perms
        return perms

    if not user_groups:
        logger.warning(f"No groups found for user {user_id}")

    # ✅ Map groups → roles
    group_mapping_yaml = yaml.safe_load(os.environ["GROUP_MAPPING"])
    group_map = (
        group_mapping_yaml.get("groups", {})
        if isinstance(group_mapping_yaml, dict)
        else group_mapping_yaml
    )

    roles = {group_map[g] for g in user_groups if g in group_map}

    if not roles:
        logger.warning(f"No roles mapped for user {user_id}")

    # ✅ Build permissions
    permissions = _build_permissions_from_roles(roles)

    _permissions_cache[user_id] = permissions
    return permissions
