"""Lighthouse RDM Database initialization functions"""

from pathlib import Path
import psycopg
from db_utils.common import get_files

current_dir = Path(__file__).resolve().parent
RDM_SCHEMAS_DDL = current_dir.parent / "db_core" / "models" / "schemas.sql"
RDM_REGISTRY_DDL = current_dir.parent / "db_core" / "models" / "registry.sql"


def execute_ddl(conn: psycopg.Connection, sql_path: str):
    with open(sql_path, "r") as file:
        sql_script = file.read()

    try:
        handler = lambda diag: print(diag.message_primary)
        conn.add_notice_handler(handler)

        with conn.cursor() as cur:
            with conn.transaction():
                cur.execute(sql_script)
    finally:
        conn.remove_notice_handler(handler)


def create_schemas(conn: psycopg.Connection):
    execute_ddl(conn, RDM_SCHEMAS_DDL)


def create_registry(conn: psycopg.Connection):
    execute_ddl(conn, RDM_REGISTRY_DDL)


def load_rdm_ddl_files(conn: psycopg.Connection, base_path: str, load_schemas: bool = False):
    # Create schemas
    if load_schemas:
        create_schemas(conn)

    # Create registry
    create_registry(conn)

    # Create map tables
    map_files = get_files(f"{base_path}/map_tables")
    for file in map_files:
        execute_ddl(conn, file)

    # Create lookup tables
    lkp_files = get_files(f"{base_path}/lookup_tables")
    for file in lkp_files:
        execute_ddl(conn, file)

    print("DDL load complete.")
