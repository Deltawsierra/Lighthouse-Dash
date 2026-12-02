from fastapi import APIRouter

from .create import router as create_router
from .delete import router as delete_router
from .tables import router as tables_router
from .update import router as update_router

router = APIRouter()

router.include_router(create_router)
router.include_router(update_router)
router.include_router(delete_router)
router.include_router(tables_router)

__all__ = ["router"]
