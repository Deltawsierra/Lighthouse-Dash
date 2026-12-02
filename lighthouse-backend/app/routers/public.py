"""Base routes which stem from the root domain"""

from fastapi import APIRouter, status

router = APIRouter()


@router.get(
    "/health",
    status_code=status.HTTP_200_OK,
    summary="Check if the api is online and available to receive requests.",
)
def health():
    return {"status": "healthy"}
