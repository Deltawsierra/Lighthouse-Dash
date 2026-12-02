import logging
from typing import Annotated

from fastapi import (
    APIRouter,
    Request,
    Response,
    Depends,
    Query,
    Path,
    Body,
    status,
    HTTPException,
)
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

from psycopg import Connection

from app.core import get_settings
from app.database import get_conn
from app.core.auth import require_permission_or_403, resolve_authorized_schemas

from app.controllers import (
    LkpTableController,
    get_lkp_table_controller as get_controller,
)
from app.models import (
    ListResponse,
    PageResponse,
    LkpTableSummary,
    LkpTableDetail,
    CodesetDetail,
    ColRelationship,
    LookupBase,
    LookupDetail,
)

logger = logging.getLogger(__name__)

router = APIRouter()
s = get_settings()

LkpControllerDep = Annotated[LkpTableController, Depends(get_controller)]
LkpKeyPathParam = Annotated[str, Path(pattern="^[0-9a-f]{64}$", title="Lookup record key")]


# Registry routes


@router.get(
    "/lkp-tables",
    status_code=status.HTTP_200_OK,
    response_model=ListResponse[LkpTableSummary],
    summary="List all currently registered lookup tables.",
)
def list_lookup_tables(
    request: Request,
    conn: Annotated[Connection, Depends(get_conn)],
    schema: Annotated[list[str] | None, Query()] = None,
):
    """Lists all lookup tables the user has access to."""

    # Define user permissions and authorized action for this endpoint
    required_action = "table:list"
    permissions = request.state.user.get("permissions", {})

    # Get list of schemas user is authorized to retrieve
    authorized_schemas = resolve_authorized_schemas(permissions, required_action, resources=schema)
    if not authorized_schemas:
        return ListResponse(data=[])

    schemas = authorized_schemas if authorized_schemas != s.SCOPE_WILDCARD else None
    return ListResponse(data=LkpTableController.list_tables(conn, schemas))


@router.get(
    "/lkp-tables/{schema_name}/{table_name}/info",
    status_code=status.HTTP_200_OK,
    response_model=LkpTableDetail,
    summary="Get registry details on the provided lookup table.",
)
def get_lookup_table_info(
    request: Request,
    lkp: LkpControllerDep,
    schema_name: str,
    table_name: str,
):
    # Check permissions
    permissions = request.state.user.get("permissions", {})
    resource = f"{schema_name}.{table_name}"
    require_permission_or_403(
        permissions,
        "table",
        resource,
        "table:read",
    )

    return lkp.get_info()


@router.get(
    "/lkp-tables/{schema_name}/{table_name}/codesets",
    status_code=status.HTTP_200_OK,
    response_model=ListResponse[CodesetDetail],
    summary="Get a list of codesets assigned to the provided lookup table.",
)
def get_lookup_table_codesets(
    request: Request,
    lkp: LkpControllerDep,
    schema_name: str,
    table_name: str,
):
    # Check permissions
    permissions = request.state.user.get("permissions", {})
    resource = f"{schema_name}.{table_name}"
    require_permission_or_403(
        permissions,
        "table",
        resource,
        "table:read",
    )

    return ListResponse(data=lkp.codesets)


@router.get(
    "/lkp-tables/{schema_name}/{table_name}/relationships",
    status_code=status.HTTP_200_OK,
    response_model=ListResponse[ColRelationship],
    summary="Get a list of attribute relationships for the provided lookup table.",
)
def get_lookup_table_relationships(
    request: Request,
    lkp: LkpControllerDep,
    schema_name: str,
    table_name: str,
):
    # Check permissions
    permissions = request.state.user.get("permissions", {})
    resource = f"{schema_name}.{table_name}"
    require_permission_or_403(
        permissions,
        "table",
        resource,
        "table:read",
    )

    # Execute controller
    return ListResponse(data=lkp.relationships)


# Data routes


# TODO: Add query parameter for specific codeset
@router.get(
    "/lkp-tables/{schema_name}/{table_name}/lookups",
    status_code=status.HTTP_200_OK,
    response_model=PageResponse[LookupDetail],
    summary="Get all records in the provided lookup table.",
)
def get_lookups(
    request: Request,
    response: Response,
    lkp: LkpControllerDep,
    schema_name: str,
    table_name: str,
    limit: Annotated[int, Query(ge=1, le=10000, description="Max rows to return.")] = 1000,
    offset: Annotated[int, Query(ge=0, description="Rows to skip.")] = 0,
    keep_default_record: Annotated[
        bool, Query(description="Include the default record in the results.")
    ] = False,
):
    # Check permissions
    permissions = request.state.user.get("permissions", {})
    resource = f"{schema_name}.{table_name}"
    require_permission_or_403(
        permissions,
        "table",
        resource,
        "table:read",
    )

    lookups, total = lkp.read_lookups(
        limit=limit, offset=offset, keep_default_record=keep_default_record
    )
    return PageResponse(data=lookups, total=total, limit=limit, offset=offset)


@router.get(
    "/lkp-tables/{schema_name}/{table_name}/lookups/{lookup_key}",
    status_code=status.HTTP_200_OK,
    response_model=LookupDetail,
    summary="Get a record from the provided lookup table.",
)
def get_lookup(
    request: Request,
    lkp: LkpControllerDep,
    schema_name: str,
    table_name: str,
    lookup_key: LkpKeyPathParam,
):
    # Check permissions
    permissions = request.state.user.get("permissions", {})
    resource = f"{schema_name}.{table_name}"
    require_permission_or_403(
        permissions,
        "table",
        resource,
        "table:read",
    )

    return lkp.read_lookup(lookup_key=lookup_key)


@router.post(
    "/lkp-tables/{schema_name}/{table_name}/lookups",
    status_code=status.HTTP_201_CREATED,
    response_model=LookupDetail,
    summary="Add a new lookup to the provided lookup table.",
)
def create_lookup(
    request: Request,
    lkp: LkpControllerDep,
    schema_name: str,
    table_name: str,
    payload: Annotated[LookupBase, Body()],
):
    # Check permissions
    permissions = request.state.user.get("permissions", {})
    resource = f"{schema_name}.{table_name}"
    require_permission_or_403(
        permissions,
        "table",
        resource,
        "table:insert",
    )

    # Validate payload
    try:
        # Dynamically load model based on registry details
        record = lkp.create_model.model_validate(payload.model_dump())

        # Validate that the provided codeset_name matches registry
        if record.codeset_name not in lkp.codeset_names:
            raise ValueError(
                f"Invalid codeset: codeset_name '{record.codeset_name}' "
                f"is not permitted for lookup table '{lkp.schema_name}.{lkp.table_name}'"
            )
    except ValidationError as e:
        raise RequestValidationError(e.errors())
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    # Upload record
    return lkp.create_lookup(request, record.model_dump())


@router.put(
    "/lkp-tables/{schema_name}/{table_name}/lookups/{lookup_key}",
    status_code=status.HTTP_200_OK,
    response_model=LookupDetail,
    summary="Update a record in the provided lookup table.",
)
def update_lookup(
    request: Request,
    response: Response,
    lkp: LkpControllerDep,
    schema_name: str,
    table_name: str,
    lookup_key: LkpKeyPathParam,
    payload: Annotated[LookupBase, Body()],
):
    # Check permissions
    permissions = request.state.user.get("permissions", {})
    resource = f"{schema_name}.{table_name}"
    require_permission_or_403(
        permissions,
        "table",
        resource,
        "table:update",
    )

    # Validate payload
    try:
        # Dynamically load model based on registry details
        record = lkp.create_model.model_validate(payload.model_dump())
    except ValidationError as e:
        raise RequestValidationError(e.errors())
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    # Update record
    record, updated = lkp.update_lookup(request, lookup_key, record.model_dump())

    if not updated:
        # TODO: Ensure header is CORS enabled
        response.headers["No-Change"] = "true"

    return record


@router.delete(
    "/lkp-tables/{schema_name}/{table_name}/lookups/{lookup_key}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a record in the provided lookup table.",
)
def remove_lookup(
    request: Request,
    lkp: LkpControllerDep,
    schema_name: str,
    table_name: str,
    lookup_key: LkpKeyPathParam,
):
    # Check permissions
    permissions = request.state.user.get("permissions", {})
    resource = f"{schema_name}.{table_name}"
    require_permission_or_403(
        permissions,
        "table",
        resource,
        "table:delete",
    )

    # Delete record
    lkp.remove_lookup(request, lookup_key)
    return
