import logging

from typing import Annotated, Self, ClassVar
from dataclasses import dataclass
from functools import cached_property
from itertools import groupby
from operator import itemgetter

from fastapi import Depends, HTTPException, status

from psycopg import Connection
from psycopg.sql import SQL, Identifier
from psycopg.rows import dict_row, class_row

from app.database import get_conn

from .lkp_tables import LkpTableController

logger = logging.getLogger(__name__)


class LkpSchemaNotFoundError(LookupError):
    pass


@dataclass(frozen=True)
class LkpSchemaDefinition:
    name: str
    description: str | None


class LkpSchemaController:
    # Attributes
    _registry_table: ClassVar[Identifier] = Identifier("registry", "lookup_schema")

    # Functions
    def __init__(
        self,
        conn: Connection,
        spec: LkpSchemaDefinition,
    ):
        """Initialize a LkpSchemaController for executing lookup schema queries."""
        # Required attributes
        self.conn = conn
        self.spec = spec

        # Passthrough attributes
        self.name = spec.name

    @classmethod
    def load(cls, conn: Connection, schema_name: str) -> Self:
        query = SQL("""
            SELECT schema_name     AS name,
                schema_desc        AS description
            FROM {registry}
            WHERE schema_name = %(schema_name)s;
        """).format(registry=cls._registry_table)
        params = {"schema_name": schema_name}

        with conn.cursor(row_factory=class_row(LkpSchemaDefinition)) as cur:
            spec = cur.execute(query, params).fetchone()

        if spec is None:
            raise LkpSchemaNotFoundError(f"{schema_name}")

        return cls(conn, spec)

    @classmethod
    def list_schemas(cls, conn: Connection, schemas: list[str] | None = None) -> list[dict]:
        query = SQL(
            "SELECT s.schema_name         AS name,"
            "\n     s.schema_desc         AS description,"
            "\n     lkp.schema_name       AS lkp_schema_name,"
            "\n     lkp.table_name        AS lkp_table_name,"
            "\n     lkp.table_desc        AS lkp_description"
            "\nFROM {schema_registry} s"
            "\nLEFT JOIN {table_registry} lkp"
            "\n     ON s.schema_name = lkp.schema_name"
        ).format(
            schema_registry=cls._registry_table,
            table_registry=LkpTableController._registry_table,
        )
        params = None

        if schemas is not None:
            query += SQL("\nWHERE s.schema_name = ANY(%(schemas)s)")
            params = {"schemas": schemas}

        query += SQL("\nORDER BY name, lkp_table_name")

        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, params)
            results = cur.fetchall()

        lkp_table_fields = {
            "lkp_schema_name": "schema_name",
            "lkp_table_name": "table_name",
            "lkp_description": "description",
        }

        lkp_schemas = []
        for name, group in groupby(results, key=itemgetter("name")):
            first = next(group)
            lkp_schemas.append(
                {
                    "name": name,
                    "description": first["description"],
                    "lookup_tables": [
                        {label: row[key] for key, label in lkp_table_fields.items()}
                        for row in (first, *group)
                        if row["lkp_table_name"] is not None
                    ],
                }
            )

        return lkp_schemas

    @cached_property
    def lkp_tables(self) -> list[dict]:
        return LkpTableController.list_tables(conn=self.conn, schemas=[self.name])

    def get_info(self) -> dict:
        return {
            "name": self.name,
            "description": self.spec.description,
            "lookup_tables": self.lkp_tables,
        }


def get_lkp_schema_controller(
    conn: Annotated[Connection, Depends(get_conn)], schema_name: str | None = None
) -> LkpSchemaController:
    try:
        return LkpSchemaController.load(conn, schema_name=schema_name)
    except LkpSchemaNotFoundError:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Lookup schema '{schema_name}' is not registered."
        ) from None
