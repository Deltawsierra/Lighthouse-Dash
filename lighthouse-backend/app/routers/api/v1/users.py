from fastapi import APIRouter, Request, status

router = APIRouter()


@router.get(
    "/user/info",
    status_code=status.HTTP_200_OK,
    summary="Get identity details for the requesting user.",
)
async def me(request: Request):
    return request.state.user
