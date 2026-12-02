import logging
from typing import Annotated

from fastapi import APIRouter, Request, Response, Depends, Query, status, HTTPException

from psycopg import Connection

from app.core import get_settings
from app.database import get_conn
from app.core.auth import require_permission_or_403, resolve_authorized_schemas
from app.controllers import (
    LkpSchemaController,
    get_lkp_schema_controller as get_controller,
)
from app.models import ListResponse, LkpSchemaDetail

logger = logging.getLogger(__name__)

router = APIRouter()
s = get_settings()

LkpSchemaControllerDep = Annotated[LkpSchemaController, Depends(get_controller)]


@router.get(
    "/lkp-schemas",
    status_code=status.HTTP_200_OK,
    response_model=ListResponse[LkpSchemaDetail],
    summary="List all reference data lookup schemas.",
)
def list_lookup_schemas(
    request: Request,
    conn: Annotated[Connection, Depends(get_conn)],
    schema: Annotated[list[str] | None, Query()] = None,
):
    # Define user permissions and authorized action for this endpoint
    required_action = "table:list"
    permissions = request.state.user.get("permissions", {})

    # Get list of schemas user is authorized to retrieve
    authorized_schemas = resolve_authorized_schemas(permissions, required_action, resources=schema)
    if not authorized_schemas:
        return ListResponse(data=[])

    schemas = authorized_schemas if authorized_schemas != s.SCOPE_WILDCARD else None
    return ListResponse(data=LkpSchemaController.list_schemas(conn, schemas))


@router.get(
    "/lkp-schemas/{schema_name}/info",
    status_code=status.HTTP_200_OK,
    response_model=LkpSchemaDetail,
    summary="Get aggregate lookup table and codeset details for a given lookup schema.",
)
def get_lookup_schema_info(
    request: Request,
    schema: LkpSchemaControllerDep,
    schema_name: str,
):
    # Check permissions
    permissions = request.state.user.get("permissions", {})
    require_permission_or_403(
        permissions,
        "schema",
        schema_name,
        "table:list",
    )

    return schema.get_info()
