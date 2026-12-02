"""Connection functions for obtaining a connection to a Databricks Lakebase instance."""

import os
import logging

import psycopg
from psycopg_pool import ConnectionPool

from databricks.sdk import WorkspaceClient
from databricks.sdk.core import Config

from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

workspace_client = None
connection_pool = None


def _is_service_principal() -> bool:
    """Deployment uses SP; local dev falls back to PAT."""
    return bool(os.getenv("DATABRICKS_CLIENT_ID"))


def _get_workspace_client():
    """Get or create the workspace client (SP for deploy, PAT for local)."""
    global workspace_client
    if workspace_client is not None:
        return workspace_client

    if _is_service_principal():
        logger.info("Initializing WorkspaceClient with Azure service principal")
        cfg = Config(
            host=os.environ["DATABRICKS_HOST"],
            azure_client_id=os.environ["DATABRICKS_CLIENT_ID"],
            azure_client_secret=os.environ["DATABRICKS_CLIENT_SECRET"],
            azure_tenant_id=os.environ["AZURE_TENANT_ID"],
            auth_type="azure-client-secret",
        )
    else:
        logger.info("Initializing WorkspaceClient with developer PAT")
        cfg = Config(
            host=os.environ["DATABRICKS_HOST"],
            token=os.environ["DATABRICKS_TOKEN"],
            auth_type="pat",
        )

    workspace_client = WorkspaceClient(config=cfg)
    logger.info("Databricks workspace client initialized")
    return workspace_client


def _get_endpoint_name(project_id: str = None, branch_id: str = None, endpoint_id: str = None):
    """Constructs an fully-qualified endpoint name for a databricks lakebase instance"""
    if not project_id:
        project_id = os.environ["PROJECT_ID"]
    if not branch_id:
        branch_id = os.environ["BRANCH_ID"]
    if not endpoint_id:
        endpoint_id = os.environ["ENDPOINT_ID"]

    return f"projects/{project_id}/branches/{branch_id}/endpoints/{endpoint_id}"


class OAuthConnection(psycopg.Connection):
    """Generates a fresh OAuth DB credential per connection (works for SP and PAT)."""

    @classmethod
    def connect(cls, conninfo="", **kwargs):
        try:
            client = _get_workspace_client()
            endpoint_name = _get_endpoint_name()
            credential = client.postgres.generate_database_credential(endpoint=endpoint_name).token
            kwargs["password"] = credential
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


def get_connection_pool(autocommit: bool = False):
    """Get or create the connection pool."""
    global connection_pool

    # Return existing pool if already initialized
    if connection_pool is not None:
        return connection_pool

    try:
        host = os.environ["PGHOST"]
        database = os.environ["DATABASE"]
        port = os.getenv("PGPORT", "5432")
        sslmode = "require"

        # SP deploys authenticate as the client_id; local PAT uses the Entra user (PGUSER)
        user = (
            os.getenv("DATABRICKS_CLIENT_ID") if _is_service_principal() else os.getenv("PGUSER")
        )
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
            min_size=1,
            max_size=10,
            max_lifetime=50 * 60,  # rotate before token expiry
            max_idle=5 * 60,
            open=True,
        )
        logger.info("Connection pool created successfully")
        return connection_pool
    except Exception as e:
        logger.error(f"Failed to create connection pool: {e}")
        raise ConnectionError(f"Connection pool initialization failed: {e}") from e
