import logging

from typing import Annotated, Self, ClassVar
from dataclasses import dataclass
from functools import cached_property
from itertools import groupby
from operator import itemgetter

from fastapi import Depends, HTTPException, status

from psycopg import Connection
from psycopg.sql import SQL, Identifier
from psycopg.rows import dict_row, class_row, scalar_row

from app.database import get_conn
from app.core import get_settings, hash_values

logger = logging.getLogger(__name__)
s = get_settings()


class MappingNotFoundError(LookupError):
    pass


class SRMController:
    def __init__(
        self,
        conn: Connection,
        mapping_table: str,
    ):
        """Initialize a CodesetController for executing codeset queries."""
        self.conn = conn
        self.table_name = mapping_table
        self.schema_name = s.MAPPING_SCHEMA

        self.default_record_code = s.DEFAULT_RECORD_CODE
        self.key_column = "source_reference_hk"
        self.scd2_meta_columns = (
            "record_hash",
            "modified_by_user_id",
            "published_by_user_id",
            "record_start_dttm",
            "record_end_dttm",
            "current_ind",
            "deleted_ind",
        )
        self.business_columns = (
            "codeset_name",
            "record_source_name",
            "source_reference_cd",
            "source_reference_name",
            "standard_lookup_hk",
            "mapping_notes",
        )
        self.hash_key_columns = (
            "codeset_name",
            "record_source_name",
            "source_reference_cd",
        )
        self.editable_columns = tuple(
            col for col in self.business_columns if col not in self.hash_key_columns
        )
        self.mapping_columns = (
            self.key_column,
            *self.scd2_meta_columns,
            *self.business_columns,
        )

    def _mapping_filters(
        self,
        codeset: str,
        source_ids: list[str] | None = None,
        include_historic: bool = False,
        include_tombstones: bool = False,
    ) -> tuple[SQL, dict]:
        """Builds the WHERE clause shared by the data and count queries."""
        filters, params = [], {}

        if codeset:
            filters.append(SQL("codeset_name = %(codeset)s"))
            params["codeset"] = codeset

        if source_ids:
            filters.append(SQL("record_source_name = ANY(%(source_ids)s)"))
            params["source_ids"] = source_ids

        if not include_historic:
            filters.append(SQL("current_ind"))

        if not include_tombstones:
            filters.append(SQL("NOT deleted_ind"))

        # Future filters go here

        if filters:
            where_clause = SQL("\nWHERE {filters}").format(filters=SQL(" AND ").join(filters))
        else:
            where_clause = SQL("")

        return where_clause, params

    def read_mappings(
        self,
        codeset: str,
        source_ids: list[str] | None = None,
        limit: int = 1000,
        offset: int = 0,
        include_historic: bool = False,
        include_tombstones: bool = False,
    ) -> dict:
        table = Identifier(self.schema_name, self.table_name)
        where_clause, filter_params = self._mapping_filters(
            codeset,
            source_ids,
            include_historic,
            include_tombstones,
        )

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
            FROM {mapping_table}
        """).format(
            columns=SQL(", ").join(Identifier(col) for col in self.mapping_columns),
            mapping_table=table,
        )
        order_clause = SQL("\nORDER BY {cols}").format(
            cols=SQL(", ").join(Identifier(col) for col in self.hash_key_columns)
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

    def read_mapping(self, mapping_key: str) -> dict:
        query = SQL("""
            SELECT {columns}
            FROM {mapping_table}
            WHERE {key_col} = %(mapping_key)s;
        """).format(
            columns=SQL(", ").join(Identifier(col) for col in self.mapping_columns),
            mapping_table=Identifier(self.schema_name, self.table_name),
            key_col=Identifier(self.key_column),
        )
        params = {"mapping_key": mapping_key}

        with self.conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, params)
            result = cur.fetchone()

        if result is None:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
                f"No record with key '{mapping_key}' exists for '{self.table_name}'.",
            )

        return result


def get_srm_controller(conn: Annotated[Connection, Depends(get_conn)]) -> SRMController:
    return SRMController(conn, s.MAPPING_TABLE)
