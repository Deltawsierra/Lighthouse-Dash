from datetime import date, time, datetime, UTC
from decimal import Decimal
from uuid import UUID
import logging

from typing import Annotated, Self, ClassVar
from dataclasses import dataclass
from functools import cached_property

from fastapi import Request, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, create_model

from psycopg import Connection
from psycopg.sql import SQL, Identifier
from psycopg.rows import dict_row, class_row, scalar_row
from psycopg.errors import UniqueViolation, ForeignKeyViolation

from .codesets import CodesetController
from app.core import get_settings, hash_values
from app.database import (
    get_conn,
    insert_record_query,
    update_record_query,
    lock_record_query,
    close_scd2_record_query,
    delete_record_query,
)
from app.models import ColRoleEnum

logger = logging.getLogger(__name__)
s = get_settings()


_TYPE_MAP = {
    "string": str,
    "int": int,
    "float": float,
    "bool": bool,
    "date": date,
    "time": time,
    "datetime": datetime,
    "numeric": Decimal,
    "uuid": UUID,
}


class LkpTableNotFoundError(LookupError):
    pass


@dataclass(frozen=True)
class LkpTableDefinition:
    # Loaded from database
    schema_name: str
    table_name: str
    description: str | None
    business_columns: tuple[str]
    primary_code: str
    primary_decode: str
    history_table: str

    # Static values for all class instances
    default_record_code: ClassVar[str] = s.DEFAULT_RECORD_CODE
    key_column: ClassVar[str] = "lookup_hk"
    scd1_meta_columns: ClassVar[tuple[str, ...]] = (
        "modified_by_user_id",
        "published_by_user_id",
        "record_start_dttm",
    )
    scd2_meta_columns: ClassVar[tuple[str, ...]] = (
        "record_hash",
        "modified_by_user_id",
        "published_by_user_id",
        "record_start_dttm",
        "record_end_dttm",
        "current_ind",
        "deleted_ind",
    )

    def __post_init__(self):
        primary_business_columns = (
            "codeset_name",
            self.primary_code,
            self.primary_decode,
        )
        secondary_business_columns = tuple(
            c for c in self.business_columns if c not in primary_business_columns
        )
        ordered_business_columns = primary_business_columns + secondary_business_columns
        object.__setattr__(self, "business_columns", ordered_business_columns)

    @cached_property
    def lkp_columns(self) -> tuple[str, ...]:
        return (
            self.key_column,
            *self.scd1_meta_columns,
            *self.business_columns,
        )

    @cached_property
    def hist_columns(self) -> tuple[str, ...]:
        return (
            self.key_column,
            *self.scd2_meta_columns,
            *self.business_columns,
        )

    @cached_property
    def hash_key_columns(self) -> tuple[str, ...]:
        return (
            "codeset_name",
            self.primary_code,
        )

    @cached_property
    def editable_columns(self) -> tuple[str, ...]:
        return tuple(col for col in self.business_columns if col not in self.hash_key_columns)


# TODO: Update all functions to handle relationships appropriately. Changes needed at least for read, insert, and update.
class LkpTableController:
    """Controller for managing a standardized lookup table.

    Attributes:
        conn (Connection): A psycopg Connection object for executing database queries.
        config (LkpTableDefinition): Lookup table definition object populated from registry.
    """

    # Attributes
    _registry_table: ClassVar[Identifier] = Identifier("registry", "lookup_table")

    # Functions

    def __init__(
        self,
        conn: Connection,
        config: LkpTableDefinition,
    ):
        """Initialize a LkpTableController for executing lookup table queries."""
        # Required attributes
        self.conn = conn
        self.spec = config

        # Passthrough attributes
        self.schema_name = config.schema_name
        self.table_name = config.table_name

    @classmethod
    def load(cls, conn: Connection, schema_name: str, table_name: str) -> Self:
        query = SQL("""
            SELECT schema_name          AS schema_name,
                table_name              AS table_name,
                table_desc              AS description,
                business_columns        AS business_columns,
                primary_code_column     AS primary_code,
                primary_decode_column   AS primary_decode,
                history_table_name      AS history_table
            FROM {table}
            WHERE schema_name = %(schema_name)s AND table_name = %(table_name)s;
        """).format(table=cls._registry_table)
        params = {"schema_name": schema_name, "table_name": table_name}

        with conn.cursor(row_factory=class_row(LkpTableDefinition)) as cur:
            config = cur.execute(query, params).fetchone()

        if config is None:
            raise LkpTableNotFoundError(f"Lookup table '{schema_name}.{table_name}' not found.")

        return cls(conn, config)

    @classmethod
    def list_tables(cls, conn: Connection, schemas: list[str] | None = None) -> list[dict]:
        query = SQL(
            "SELECT schema_name AS schema_name,"
            "\n   table_name AS table_name,"
            "\n   table_desc AS description"
            "\nFROM {table}"
        ).format(table=cls._registry_table)
        params = None

        if schemas is not None:
            query += SQL("\nWHERE schema_name = ANY(%(schemas)s)")
            params = {"schemas": schemas}

        query += SQL("\nORDER BY schema_name, table_name")

        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, params)
            results = cur.fetchall()

        return results

    @cached_property
    def create_model(self) -> type[BaseModel]:
        """Dynamically create a pydantic model for validating lookup table business columns."""
        fields = {}
        for col in self.spec.business_columns:
            info = self.column_data_types[col]
            py_type = _TYPE_MAP[info["datatype"]]
            fields[col] = (py_type | None, None) if info["nullable"] else (py_type, ...)
        return create_model(
            f"{self.table_name}_Create",
            __config__=ConfigDict(extra="forbid", str_strip_whitespace=True, str_min_length=1),
            **fields,
        )

    @property
    def qualified_name(self) -> str:
        return f"{self.schema_name}.{self.table_name}"

    @cached_property
    def codesets(self) -> list[dict]:
        query = SQL(
            "SELECT codeset_name        AS name,"
            "\n   codeset_desc          AS description,"
            "\n   standard_lookup_ind   AS has_lookup,"
            "\n   lookup_schema         AS lookup_schema,"
            "\n   lookup_table          AS lookup_table,"
            "\n   mapping_table         AS mapping_table"
            "\nFROM {table}"
            "\nWHERE lookup_schema = %(schema_name)s"
            "\n   AND lookup_table = %(table_name)s"
            "\nORDER BY codeset_name;"
        ).format(table=CodesetController._registry_table)
        params = {"schema_name": self.schema_name, "table_name": self.table_name}

        with self.conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, params)
            results = cur.fetchall()

        # Format response
        return results

    @cached_property
    def codeset_names(self) -> set[str]:
        return set(codeset["name"] for codeset in self.codesets)

    @cached_property
    def relationships(self) -> list[dict]:
        # TODO: Look into having this operation leverage a relationship data class
        query = SQL("""
            SELECT source_column,
                target_schema,
                target_table, 
                target_codesets, 
                display_columns
            FROM registry.relationship
            WHERE source_schema = %(schema_name)s 
                AND source_table = %(table_name)s
            ORDER BY source_column;
        """)
        params = {"schema_name": self.schema_name, "table_name": self.table_name}

        with self.conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, params)
            results = cur.fetchall()

        return results

    @cached_property
    def rowcount(self) -> int:
        query = SQL("""
            SELECT COUNT(*) FROM {lookup_table}
        """).format(lookup_table=Identifier(self.schema_name, self.table_name))

        with self.conn.cursor(row_factory=scalar_row) as cur:
            cur.execute(query)
            count = cur.fetchone()

        return count

    @cached_property
    def column_data_types(self) -> dict:
        query = SQL("""
            SELECT
                a.attname          AS column_name,
                NOT a.attnotnull   AS nullable,
                t.typname          AS type_name
            FROM pg_catalog.pg_attribute a
            JOIN pg_catalog.pg_type t
                ON t.oid = a.atttypid
            WHERE a.attrelid = to_regclass(%(lookup_table)s)
                AND a.attnum > 0
                AND NOT a.attisdropped
            ORDER BY a.attnum;
        """)
        params = {"lookup_table": self.qualified_name}

        with self.conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, params)
            results = cur.fetchall()

        column_types = {}
        for row in results:
            column_types[row["column_name"]] = {
                "nullable": row["nullable"],
                "datatype": s.PG_DATATYPE_MAP.get(row["type_name"], "string"),
            }

        return column_types

    def _build_history_record(
        self,
        key: str,
        values: dict,
        timestamp: datetime,
        modified_by: str,
        published_by: str,
        deleted: bool = False,
    ) -> dict:
        """Constructs a new history record from the key and business values."""
        version = {
            self.spec.key_column: key,
            **values,
            "record_hash": hash_values(*(values[col] for col in self.spec.business_columns)),
            "modified_by_user_id": modified_by,
            "published_by_user_id": published_by,
            "record_start_dttm": timestamp,
            "record_end_dttm": s.MAX_TIMESTAMP,
            "current_ind": True,
            "deleted_ind": deleted,
        }
        return {col: version[col] for col in self.spec.hist_columns}

    def _write_scd2_record(self, cur, record: dict, skip_duplicates: bool = False) -> bool:
        """Close the current history record and insert `record` as the new current one."""
        key_col = self.spec.key_column

        # Close previous record
        close_query = close_scd2_record_query(
            schema=self.schema_name,
            table=self.spec.history_table,
            record_key_col=key_col,
            skip_duplicates=skip_duplicates,
        )
        cur.execute(
            close_query,
            params={
                "record_end_dttm": record["record_start_dttm"],
                key_col: record[key_col],
                "record_hash": record["record_hash"],
            },
        )

        if cur.rowcount > 1:
            logger.critical(
                "Operation closed multiple SCD2 records for single key: (key=%s)", record[key_col]
            )
        if skip_duplicates and cur.rowcount == 0:
            return False

        # Insert new record
        insert_query = insert_record_query(
            self.schema_name, self.spec.history_table, columns=self.spec.hist_columns
        )
        cur.execute(insert_query, record)

        return True

    def get_column_objects(self):
        columns = self.spec.lkp_columns
        col_types = self.column_data_types

        col_objects = []
        for col in columns:
            match col:
                case x if x == self.spec.key_column:
                    role = ColRoleEnum.KEY
                case x if x in self.spec.scd1_meta_columns:
                    role = ColRoleEnum.METADATA
                case _:
                    role = ColRoleEnum.BUSINESS

            col_objects.append(
                {
                    "name": col,
                    "role": role,
                    "datatype": col_types[col]["datatype"],
                    "nullable": col_types[col]["nullable"],
                    "editable": col in self.spec.editable_columns,
                }
            )

        return col_objects

    def get_info(self) -> dict:
        return {
            "schema_name": self.schema_name,
            "table_name": self.table_name,
            "description": self.spec.description,
            "row_count": self.rowcount,
            "key_column": self.spec.key_column,
            "primary_code": self.spec.primary_code,
            "primary_decode": self.spec.primary_decode,
            "columns": self.get_column_objects(),
            "codesets": self.codesets,
            "relationships": self.relationships,
        }

    def _lookup_filters(self, keep_default_record: bool) -> tuple[SQL, dict]:
        """Builds the WHERE clause shared by the data and count queries."""
        filters, params = [], {}

        if not keep_default_record:
            filters.append(
                SQL("{primary_code} <> %(default_record_code)s").format(
                    primary_code=Identifier(self.spec.primary_code)
                )
            )
            params["default_record_code"] = self.spec.default_record_code

        # Future filters go here

        if filters:
            where_clause = SQL("\nWHERE {filters}").format(filters=SQL(" AND ").join(filters))
        else:
            where_clause = SQL("")

        return where_clause, params

    def read_lookups(
        self,
        limit: int = 1000,
        offset: int = 0,
        keep_default_record: bool = False,
    ) -> dict:
        table = Identifier(self.schema_name, self.table_name)
        where_clause, filter_params = self._lookup_filters(keep_default_record)

        # Fetch total rows
        count_query = SQL("SELECT COUNT(*) FROM {table}").format(table=table)
        with self.conn.cursor(row_factory=scalar_row) as cur:
            total = cur.execute(count_query + where_clause, filter_params).fetchone()

        # Skip the data query when the page is past the end
        if offset >= total:
            return [], total

        # Define data query
        data_query = SQL("""
            SELECT {columns}
            FROM {lookup_table}
        """).format(
            columns=SQL(", ").join(Identifier(col) for col in self.spec.lkp_columns),
            lookup_table=table,
        )
        order_clause = SQL("\nORDER BY codeset_name, {col}").format(
            col=Identifier(self.spec.primary_code)
        )
        pagination_clause = SQL("\nLIMIT %(limit)s OFFSET %(offset)s")
        data_query += where_clause + order_clause + pagination_clause

        # Set query parameters
        params = {
            **filter_params,
            "limit": limit,
            "offset": offset,
        }

        with self.conn.cursor(row_factory=dict_row) as cur:
            cur.execute(data_query, params)
            results = cur.fetchall()

        return results, total

    def read_lookup(self, lookup_key: str) -> dict:
        query = SQL("""
            SELECT {columns}
            FROM {lookup_table}
            WHERE {key_col} = %(lookup_key)s;
        """).format(
            columns=SQL(", ").join(Identifier(col) for col in self.spec.lkp_columns),
            lookup_table=Identifier(self.schema_name, self.table_name),
            key_col=Identifier(self.spec.key_column),
        )
        params = {"lookup_key": lookup_key}

        with self.conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, params)
            result = cur.fetchone()

        if result is None:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
                f"No record with key '{lookup_key}' exists for '{self.qualified_name}'.",
            )

        return result

    def create_lookup(self, request: Request, record: dict):
        logger.debug("Creating new lookup record for %s: %s", self.table_name, record)

        # Hydrate record metadata
        username = request.state.user.get("username", s.SYSTEM_USER)
        lookup_key = hash_values(*(record[col] for col in self.spec.hash_key_columns))
        insert_record = self._build_history_record(
            lookup_key,
            record,
            timestamp=datetime.now(UTC),
            modified_by=username,
            published_by=username,
        )

        # Prevent creation of records with default record code
        primary_code = insert_record[self.spec.primary_code]
        primary_code = primary_code.upper() if isinstance(primary_code, str) else primary_code
        if primary_code == self.spec.default_record_code:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                "Provided code value reserved for the default record.",
            )

        # Split out current state lookup record values
        lkp_record = {col: insert_record[col] for col in self.spec.lkp_columns}

        try:
            with self.conn.transaction():
                with self.conn.cursor(row_factory=dict_row) as cur:
                    # Insert lookup record (current state, SCD1)
                    lkp_query = insert_record_query(
                        schema=self.schema_name,
                        table=self.table_name,
                        columns=self.spec.lkp_columns,
                        returning=True,
                    )
                    cur.execute(lkp_query, lkp_record)
                    created = cur.fetchone()

                    # Insert history record (SCD2)
                    self._write_scd2_record(cur, insert_record)

        except UniqueViolation:
            raise HTTPException(status.HTTP_409_CONFLICT, "Record already exists.") from None

        return created

    def update_lookup(self, request: Request, lookup_key: str, record: dict) -> tuple[dict, bool]:
        logger.debug(
            "Updating lookup record (key=%s) for %s: %s", lookup_key, self.table_name, record
        )
        key_col = self.spec.key_column
        username = request.state.user.get("username", s.SYSTEM_USER)

        # Validate provided codeset_name and primary_code match lookup_key
        hash_key_values = tuple(record[col] for col in self.spec.hash_key_columns)
        if hash_values(*hash_key_values) != lookup_key:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_ENTITY,
                f"Attempted to modify an immutable field ('codeset_name' or '{self.spec.primary_code}'). "
                "To change these values, instead retire the record and create a new one.",
            )

        try:
            with self.conn.transaction():
                with self.conn.cursor(row_factory=dict_row) as cur:
                    # Lock current record or raise error if not exists
                    lock_query = lock_record_query(
                        schema=self.schema_name,
                        table=self.table_name,
                        columns=self.spec.lkp_columns,
                        key_col=key_col,
                    )
                    cur.execute(lock_query, params={key_col: lookup_key})
                    current = cur.fetchone()

                    if current is None:
                        raise HTTPException(
                            status.HTTP_404_NOT_FOUND,
                            f"No record with key '{lookup_key}' exists in '{self.qualified_name}'.",
                        )

                    # Prevent updates to the default record
                    if current[self.spec.primary_code] == self.spec.default_record_code:
                        raise HTTPException(
                            status.HTTP_409_CONFLICT,
                            "Attempted to modify the default record.",
                        )

                    # Populate new record version metadata
                    new_version = self._build_history_record(
                        lookup_key,
                        record,
                        timestamp=datetime.now(UTC),
                        modified_by=username,
                        published_by=username,
                    )

                    # Update history table; return existing record if no values changed
                    if not self._write_scd2_record(cur, new_version, skip_duplicates=True):
                        logger.debug("No changes detected for lookup record (key=%s)", lookup_key)
                        return current, False

                    # Update current state lookup record
                    lkp_record = {col: new_version[col] for col in self.spec.lkp_columns}
                    lkp_query = update_record_query(
                        self.schema_name,
                        self.table_name,
                        columns=self.spec.lkp_columns,
                        key_column=key_col,
                        returning=True,
                    )
                    cur.execute(lkp_query, lkp_record)
                    updated = cur.fetchone()

        except UniqueViolation:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                "A conflicting history version already exists for this record.",
            ) from None

        return updated, True

    def remove_lookup(self, request: Request, lookup_key: str) -> bool:
        logger.debug("Removing lookup record (key=%s) from %s", lookup_key, self.table_name)
        key_col = self.spec.key_column
        username = request.state.user.get("username", s.SYSTEM_USER)

        try:
            with self.conn.transaction():
                with self.conn.cursor(row_factory=dict_row) as cur:
                    # Lock current record or raise error if not exists
                    lock_query = lock_record_query(
                        schema=self.schema_name,
                        table=self.table_name,
                        columns=self.spec.lkp_columns,
                        key_col=key_col,
                    )
                    cur.execute(lock_query, {key_col: lookup_key})
                    current = cur.fetchone()

                    if current is None:
                        raise HTTPException(
                            status.HTTP_404_NOT_FOUND,
                            f"No record with key '{lookup_key}' found in '{self.qualified_name}'.",
                        )

                    # Verify record is not the default record
                    if current[self.spec.primary_code] == self.spec.default_record_code:
                        raise HTTPException(
                            status.HTTP_409_CONFLICT,
                            "Attempted to delete the default record.",
                        )

                    # Verify record does not have active mappings
                    # TODO: Create functionality to reset active mappings to default records. Should live in map controller.
                    map_query = SQL(
                        "SELECT record_source_name FROM {table} "
                        "WHERE standard_lookup_hk = %(lookup_key)s"
                        "   AND current_ind AND NOT deleted_ind"
                    ).format(table=Identifier(s.MAPPING_SCHEMA, s.MAPPING_TABLE))
                    results = cur.execute(map_query, params={"lookup_key": lookup_key}).fetchall()
                    if results:
                        raise HTTPException(
                            status.HTTP_409_CONFLICT,
                            f"Record has active source code mappings",
                        )

                    # Drop current state record
                    lkp_query = delete_record_query(
                        schema=self.schema_name,
                        table=self.table_name,
                        record_key_col=key_col,
                    )
                    cur.execute(lkp_query, params={key_col: lookup_key})

                    # Close history record and insert tombstone record
                    last_values = {col: current[col] for col in self.spec.business_columns}
                    tombstone = self._build_history_record(
                        lookup_key,
                        last_values,
                        timestamp=datetime.now(UTC),
                        modified_by=username,
                        published_by=username,
                        deleted=True,
                    )
                    self._write_scd2_record(cur, tombstone)

        except ForeignKeyViolation:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                "Record is referenced by other records.",
            ) from None

        return True


def get_lkp_table_controller(
    conn: Annotated[Connection, Depends(get_conn)], schema_name: str, table_name: str
) -> LkpTableController:
    try:
        return LkpTableController.load(conn, schema_name=schema_name, table_name=table_name)
    except LkpTableNotFoundError:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            f"No lookup table named '{table_name}' registered for schema '{schema_name}'",
        ) from None
