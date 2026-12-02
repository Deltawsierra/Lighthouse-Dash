import logging

from typing import Annotated, Self, ClassVar
from dataclasses import dataclass

from fastapi import Depends, HTTPException, status

from psycopg import Connection
from psycopg.sql import SQL, Identifier
from psycopg.rows import dict_row, class_row

from app.database import get_conn

logger = logging.getLogger(__name__)


class CodesetNotFoundError(LookupError):
    pass


@dataclass(frozen=True)
class CodesetDefinition:
    name: str
    description: str | None
    has_lookup: bool
    lookup_schema: str | None
    lookup_table: str | None
    mapping_table: str

    def __post_init__(self):
        if self.has_lookup and (not self.lookup_schema or not self.lookup_table):
            raise ValueError(
                "lookup table reference missing when required."
            )


class CodesetController:
    # Attributes

    _registry_table: ClassVar[Identifier] = Identifier("registry", "codeset")

    # Functions

    def __init__(
        self,
        conn: Connection,
        spec: CodesetDefinition,
    ):
        """Initialize a LkpTableController for executing lookup table queries."""
        # Required attributes
        self.conn = conn
        self.spec = spec

        # Passthrough attributes
        self.name = spec.name

    @classmethod
    def load(cls, conn: Connection, codeset: str) -> Self:
        query = SQL("""
            SELECT codeset_name     AS name,
                codeset_desc        AS description,
                standard_lookup_ind AS has_lookup,
                lookup_schema       AS lookup_schema,
                lookup_table        AS lookup_table,
                mapping_table       AS mapping_table
            FROM {registry}
            WHERE codeset_name = %(codeset)s;
        """).format(registry=cls._registry_table)
        params = {"codeset": codeset}

        with conn.cursor(row_factory=class_row(CodesetDefinition)) as cur:
            spec = cur.execute(query, params).fetchone()

        if spec is None:
            raise CodesetNotFoundError(f"{codeset}")

        return cls(conn, spec)

    @classmethod
    def list_codesets(cls, conn: Connection, schemas: list[str] | None = None) -> list[dict]:
        query = SQL(
            "SELECT codeset_name        AS name,"
            "\n   codeset_desc          AS description,"
            "\n   standard_lookup_ind   AS has_lookup,"
            "\n   lookup_schema         AS lookup_schema,"
            "\n   lookup_table          AS lookup_table,"
            "\n   mapping_table         AS mapping_table"
            "\nFROM {table}"
        ).format(table=cls._registry_table)
        params = None

        if schemas is not None:
            query += SQL("\nWHERE lookup_schema = ANY(%(schemas)s)")
            params = {"schemas": schemas}

        query += SQL("\nORDER BY codeset_name")

        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, params)
            results = cur.fetchall()

        return results

    def get_info(self) -> dict:
        return {
            "name": self.name,
            "description": self.spec.description,
            "has_lookup": self.spec.has_lookup,
            "lookup_schema": self.spec.lookup_schema,
            "lookup_table": self.spec.lookup_table,
            "mapping_table": self.spec.mapping_table,
        }


def get_codeset_controller(
    conn: Annotated[Connection, Depends(get_conn)], codeset_name: str | None = None
) -> CodesetController:
    try:
        return CodesetController.load(conn, codeset=codeset_name)
    except CodesetNotFoundError:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Codeset '{codeset_name}' is not registered"
        ) from None
