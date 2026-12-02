import logging
from typing import Annotated

from fastapi import APIRouter, Request, Response, Depends, status, HTTPException

from psycopg import Connection

from app.core import get_settings
from app.database import get_conn
from app.core.auth import require_permission_or_403

logger = logging.getLogger(__name__)

router = APIRouter()
s = get_settings()

# TODO: Implement this router


@router.get(
    "/lkp-schemas",
    status_code=status.HTTP_200_OK,
    summary="List all reference data lookup schemas.",
)
def get_schemas(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_conn)],  # Possibly not needed
):
    # This should return a list of the objects returned by the below endpoint
    pass


@router.get(
    "/lkp-schemas/{schema_name}",
    status_code=status.HTTP_200_OK,
    summary="Get aggregate lookup table and codeset details for a given lookup schema.",
)
def get_schema(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_conn)],  # Possibly not needed
):
    # This should return an object with schema details and a list of tables in that schema
    pass
