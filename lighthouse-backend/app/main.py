from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI

from app.core import initilize_logging, get_settings
from app.database import get_connection_pool
from app.middleware import AuthMiddleware
from app.routers import public_router
from app.routers import api_v1_router
from app.v0.routes import router as api_v0_router

initilize_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # On startup
    get_settings()
    app.state.db_pool = None
    try:
        # Initialize connection pool
        app.state.db_pool = get_connection_pool(autocommit=True)
        app.state.db_pool.open()
        logger.debug("Connection pool opened; waiting for minimum connections.")
        app.state.db_pool.wait()
        logger.info("Database connection pool initialized successfully.")

    except ConnectionError:
        logger.exception(f"Database connection pool failed to initialize.")
        logger.warning(
            "Service will start but database operations will fail until connection is restored."
        )
    except Exception:
        logger.exception("Unexpected error initializing connection pool.")
        logger.warning("Service will start but database operations may fail.")

    yield

    # On shutdown
    try:
        # Close connection pool
        if app.state.db_pool is not None:
            app.state.db_pool.close()
    except Exception:
        logger.exception("Failed to close connection pool.")


# TODO: Turn permissions checks into a full middleware implementation
# TODO: Implement a more robust error handeling solution
# TODO: Review and improve all logging
# TODO: Update docstrings for all functions and classes; create additonal docs.
# TODO: Add a lookup schemas registry table
# TODO: Add CORS Middleware
def create_app() -> FastAPI:
    app = FastAPI(lifespan=lifespan)

    app.include_router(public_router, tags=["Public"])
    app.include_router(api_v1_router, prefix="/api/v1")
    app.include_router(api_v0_router, prefix="/api/v0", tags=["api/v0"], deprecated=True)

    return app


app = create_app()
app.add_middleware(AuthMiddleware)
