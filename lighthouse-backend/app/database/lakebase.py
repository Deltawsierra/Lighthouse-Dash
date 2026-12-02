import logging
import functools

import psycopg
from psycopg_pool import ConnectionPool, PoolTimeout

from databricks.sdk import WorkspaceClient
from databricks.sdk.core import Config

from fastapi import Request, HTTPException

from app.core import get_settings

logger = logging.getLogger(__name__)


def _is_service_principal() -> bool:
    """Deployment uses SP; local dev falls back to PAT."""
    return bool(get_settings().DATABRICKS_CLIENT_ID)


@functools.cache
def _get_workspace_client():
    """Get or create the workspace client (SP for deploy, PAT for local)."""
    s = get_settings()
    try:
        if _is_service_principal():
            logger.info("Initializing WorkspaceClient with Azure service principal")
            missing = [
                n
                for n, v in (
                    ("DATABRICKS_HOST", s.DATABRICKS_HOST),
                    ("DATABRICKS_CLIENT_ID", s.DATABRICKS_CLIENT_ID),
                    ("DATABRICKS_CLIENT_SECRET", s.DATABRICKS_CLIENT_SECRET),
                    ("AZURE_TENANT_ID", s.AZURE_TENANT_ID),
                )
                if not v
            ]
            if missing:
                raise ConnectionError(f"Missing SP settings: {', '.join(missing)}")

            cfg = Config(
                host=s.DATABRICKS_HOST,
                azure_client_id=s.DATABRICKS_CLIENT_ID,
                azure_client_secret=s.DATABRICKS_CLIENT_SECRET,
                azure_tenant_id=s.AZURE_TENANT_ID,
                auth_type="azure-client-secret",
            )
        else:
            logger.info("Initializing WorkspaceClient with developer PAT")
            missing = [
                n
                for n, v in (
                    ("DATABRICKS_HOST", s.DATABRICKS_HOST),
                    ("DATABRICKS_TOKEN", s.DATABRICKS_TOKEN),
                )
                if not v
            ]
            if missing:
                raise ConnectionError(f"Missing PAT settings: {', '.join(missing)}")

            cfg = Config(
                host=s.DATABRICKS_HOST,
                token=s.DATABRICKS_TOKEN,
                auth_type="pat",
            )

        workspace_client = WorkspaceClient(config=cfg)
        logger.info("Databricks workspace client initialized")
        return workspace_client

    except Exception as e:
        logger.exception(f"Failed to initialize Databricks workspace client.")
        raise ConnectionError(f"Could not connect to Databricks workspace: {e}") from e


def _get_endpoint_name():
    name = get_settings().LAKEBASE_ENDPOINT_NAME
    if not name:
        raise ValueError(
            "LAKEBASE_ENDPOINT_NAME must be set (format: projects/<id>/branches/<id>/endpoints/<id>)"
        )
    return name


class OAuthConnection(psycopg.Connection):
    """Generates a fresh OAuth DB credential per connection (works for SP and PAT)."""

    @classmethod
    def connect(cls, conninfo="", **kwargs):
        try:
            client = _get_workspace_client()
            endpoint_name = _get_endpoint_name()
            credential = client.postgres.generate_database_credential(endpoint=endpoint_name)
            kwargs["password"] = credential.token
            return super().connect(conninfo, **kwargs)
        except ValueError:
            logger.exception(f"Configuration error.")
            raise
        except ConnectionError:
            logger.exception(f"Workspace connection error.")
            raise
        except Exception as e:
            logger.exception(f"Failed to establish database connection.")
            raise ConnectionError(f"Database connection failed.") from e


def get_connection_pool(
    autocommit: bool = False,
    min_size: int = 1,
    max_size: int = 10,
):
    """Get or create the connection pool."""
    try:
        s = get_settings()
        database = s.DATABASE
        host = s.PGHOST
        port = s.PGPORT or "5432"
        sslmode = "require"

        # SP deploys authenticate as the client_id; local PAT uses the Entra user (PGUSER)
        user = s.DATABRICKS_CLIENT_ID if _is_service_principal() else s.PGUSER
        if not user:
            raise ValueError(
                "DB user not resolved: set DATABRICKS_CLIENT_ID (deploy) or PGUSER (local)"
            )

        conninfo = f"dbname={database} user={user} host={host} port={port} sslmode={sslmode}"
        logger.info(
            f"Creating connection pool db={database} host={host} port={port} user={user} "
            f"mode={'sp' if _is_service_principal() else 'pat'}"
        )

        connection_pool = ConnectionPool(
            conninfo=conninfo,
            connection_class=OAuthConnection,
            kwargs={"autocommit": autocommit},
            min_size=min_size,
            max_size=max_size,
            max_lifetime=50 * 60,
            max_idle=5 * 60,
            open=False,
        )
        logger.info("Connection pool created successfully")
        return connection_pool
    except Exception as e:
        logger.exception(f"Failed to create connection pool.")
        raise ConnectionError(f"Connection pool initialization failed: {e}") from e


def get_conn(request: Request):
    pool = getattr(request.app.state, "db_pool", None)

    if pool is None:
        raise HTTPException(503, "Database connection unavailable. Please try again later.")

    try:
        with pool.connection() as conn:
            logger.debug("Retrieved new database connection.")
            yield conn
    except PoolTimeout as e:
        logger.error("Timed out waiting for a database connection")
        raise HTTPException(503, "Database connection unavailable. Please try again later.") from e
