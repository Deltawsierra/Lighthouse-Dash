import logging
from typing import Annotated

from fastapi import APIRouter, Request, Response, Depends, Query, status, HTTPException

from psycopg import Connection

from app.database import get_conn
from app.core import get_settings
from app.core.auth import require_permission_or_403, resolve_authorized_schemas
from app.controllers import (
    CodesetController,
    get_codeset_controller as get_controller,
)
from app.models import ListResponse, CodesetDetail

logger = logging.getLogger(__name__)

router = APIRouter()
s = get_settings()

CodesetControllerDep = Annotated[CodesetController, Depends(get_controller)]

# Registry routes


# TODO: Figure out how to handle permissions for codeset objects in registry
@router.get(
    "/codesets",
    status_code=status.HTTP_200_OK,
    response_model=ListResponse[CodesetDetail],
    summary="List all currently registered codesets.",
)
def get_codesets(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_conn)],
    schema: Annotated[list[str] | None, Query()] = None,
):
    """Lists all codesets the user has access to."""

    # Define user permissions and authorized action for this endpoint
    required_action = "codeset:list"
    permissions = request.state.user.get("permissions", {})

    # Get list of schemas user is authorized to retrieve
    authorized_schemas = resolve_authorized_schemas(permissions, required_action, resources=schema)
    if not authorized_schemas:
        return {"count": 0, "data": []}

    schemas = authorized_schemas if authorized_schemas != s.SCOPE_WILDCARD else None
    return ListResponse(data=CodesetController.list_codesets(conn, schemas))


@router.get(
    "/codesets/{codeset_name}/info",
    status_code=status.HTTP_200_OK,
    response_model=CodesetDetail,
    summary="Get registry details on the provided codeset.",
)
def get_codeset_info(
    request: Request,
    response: Response,
    codeset: CodesetControllerDep,
    codeset_name: str,
):
    # Check permissions
    permissions = request.state.user.get("permissions", {})
    require_permission_or_403(
        permissions,
        "platform",
        codeset_name,
        "registry:read",
    )

    return codeset.get_info()
