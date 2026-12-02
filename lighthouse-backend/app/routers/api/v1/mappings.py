import logging
from typing import Annotated

from fastapi import APIRouter, Request, Response, Depends, Query, Path, status

from app.core import get_settings
from app.database import get_conn
from app.core.auth import require_permission_or_403, resolve_authorized_schemas
from app.controllers import (
    SRMController,
    get_srm_controller as get_controller,
)
from app.models import (
    ListResponse,
    PageResponse,
    MappingDetail,
)

logger = logging.getLogger(__name__)

router = APIRouter()
s = get_settings()

SRMControllerDep = Annotated[SRMController, Depends(get_controller)]
MappingKeyPathParam = Annotated[str, Path(pattern="^[0-9a-f]{64}$", title="Mapping record key")]


@router.get(
    "/mappings",
    status_code=status.HTTP_200_OK,
    response_model=PageResponse[MappingDetail],
    summary="Get all source system code mappings.",
)
def get_mappings(
    request: Request,
    srm: SRMControllerDep,
    codeset_name: Annotated[str, Query(description="Codeset to return mappings for.")],
    source_id: Annotated[
        list[str] | None, Query(description="ID of source system to include in the results.")
    ] = None,
    limit: Annotated[int, Query(ge=1, le=10000, description="Max rows to return.")] = 1000,
    offset: Annotated[int, Query(ge=0, description="Rows to skip.")] = 0,
    include_historic: Annotated[
        bool, Query(description="Include historic records in the results.")
    ] = False,
    include_tombstones: Annotated[
        bool,
        Query(description="Include current delete records (tombstone records) in the results."),
    ] = False,
):
    # TODO: Implement authorization for this route
    # permissions = request.state.user.get("permissions", {})
    # resource = codeset_name
    # require_permission_or_403(
    #     permissions,
    #     "platform",
    #     resource,
    #     "codeset:read",
    # )

    mappings, total = srm.read_mappings(
        codeset=codeset_name,
        source_ids=source_id,
        limit=limit,
        offset=offset,
        include_historic=include_historic,
        include_tombstones=include_tombstones,
    )
    return PageResponse(data=mappings, total=total, limit=limit, offset=offset)


@router.get(
    "/mappings/{mapping_key}",
    status_code=status.HTTP_200_OK,
    response_model=MappingDetail,
    summary="Get a source system code mapping.",
)
def get_mapping(
    request: Request,
    srm: SRMControllerDep,
    mapping_key: MappingKeyPathParam,
):
    # TODO: Implement authorization for this route
    # permissions = request.state.user.get("permissions", {})
    # resource = s.MAPPING_TABLE
    # require_permission_or_403(
    #     permissions,
    #     "table",
    #     resource,
    #     "table:read",
    # )

    return srm.read_mapping(mapping_key=mapping_key)


@router.post(
    "/mappings",
    status_code=status.HTTP_201_CREATED,
    summary="Create a new source system code mapping.",
)
def create_mapping(request: Request, response: Response, codeset_name: str, source_id: str):
    pass


@router.put(
    "/mappings/{mapping_key}",
    status_code=status.HTTP_200_OK,
    summary="Update a source system code mapping.",
)
def update_mapping(request: Request, response: Response, mapping_key: MappingKeyPathParam):
    pass


@router.patch(
    "/mappings/{mapping_key}/map",
    status_code=status.HTTP_200_OK,
    summary="Map a source code to a new lookup record.",
)
def map_source_code(request: Request, response: Response, mapping_key: MappingKeyPathParam):
    pass


@router.delete(
    "/mappings/{mapping_key}",
    status_code=status.HTTP_200_OK,
    summary="Delete a source system code mapping",
)
def delete_mapping(request: Request, response: Response, mapping_key: MappingKeyPathParam):
    pass
