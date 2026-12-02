from fastapi import APIRouter, Request, Response, Query, status

router = APIRouter()


@router.get(
    "/mappings",
    status_code=status.HTTP_200_OK,
    summary="Get all source system code mappings.",
)
def get_mappings(request: Request, response: Response, codeset_name: str, source_id: str = None):
    pass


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
def update_mapping(request: Request, response: Response, mapping_key: str):
    pass


@router.patch(
    "/mappings/{mapping_key}/map",
    status_code=status.HTTP_200_OK,
    summary="Map a source code to a new lookup record.",
)
def map_source_code(request: Request, response: Response, mapping_key: str):
    pass


@router.delete(
    "/mappings/{mapping_key}",
    status_code=status.HTTP_200_OK,
    summary="Delete a source system code mapping",
)
def delete_mapping(request: Request, response: Response, mapping_key: str):
    pass
