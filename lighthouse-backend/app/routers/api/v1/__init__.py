from fastapi import APIRouter

from .users import router as users_router
from .codesets import router as codesets_router
from .lkp_schemas import router as lkp_schemas_router
from .lkp_tables import router as lkp_tables_router
from .mappings import router as mappings_router

router = APIRouter()

router.include_router(users_router, tags=["Users"])
router.include_router(codesets_router, tags=["Codesets"])
router.include_router(lkp_schemas_router, tags=["Lookup Schemas"])
router.include_router(lkp_tables_router, tags=["Lookup Tables"])
router.include_router(mappings_router, tags=["Mappings"])

__all__ = ["router"]
