import logging
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Query, Request, Response, Depends
from psycopg import sql, Connection

from app.core import get_settings
from app.database import get_conn
from app.core.auth import require_permission_or_403
from app.v0.middleware import get_schema

logger = logging.getLogger(__name__)

router = APIRouter()

"""THIS FUNCTIONALITY IS NOT NEEDED"""
# @router.delete("/tables/{table_name}/columns/{column_name}")
# def drop_column(
#     request: Request,
#     response: Response,
#     table_name: str,
#     column_name: str,
# ):
#     """Drops a column from the specified table."""

#     settings = get_settings()
#     resource = f"{settings.SCHEMA}.{table_name}"
#     user = getattr(request.state, "user", None) or {}
#     permissions = user.get("permissions", {}) or {}

#     assert_permission(permissions, resource, "table", "table:alter")

#     schema_name = get_schema()

#     try:
#         pool = get_connection_pool()
#     except ConnectionError as e:
#         logger.error(f"Failed to get connection pool: {e}")
#         raise HTTPException(
#             status_code=503,
#             detail="Database connection unavailable. Please try again later.",
#         )

#     try:
#         with pool.connection() as conn:
#             with conn.cursor() as cursor:
#                 query = sql.SQL("""
#                     ALTER TABLE {}.{}
#                     DROP COLUMN {}
#                 """).format(
#                     sql.Identifier(schema_name),
#                     sql.Identifier(table_name),
#                     sql.Identifier(column_name),
#                 )

#                 cursor.execute(query)
#                 conn.commit()

#                 return {
#                     "status": "success",
#                     "message": f"Column '{column_name}' dropped from '{table_name}'.",
#                 }
#     except HTTPException:
#         raise
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=f"Database query failed: {e}")


@router.delete("/tables/{table_name}/{row_key}")
def delete_record(
    request: Request,
    response: Response,
    table_name: str,
    row_key: str,
    conn: Connection = Depends(get_conn),
    key_column: str = Query("_id_", description="Primary key column name"),
):
    """Soft deletes a row by creating a new version with _action_ = 'delete'."""

    settings = get_settings()
    scope = f"{settings.SCHEMA}.{table_name}"
    user = getattr(request.state, "user", None) or {}
    permissions = user.get("permissions", {}) or {}

    require_permission_or_403(permissions, "table", scope, "table:delete")

    schema_name = get_schema()

    if not conn:
        logger.error(f"Failed to get database connection.")
        raise HTTPException(
            status_code=503,
            detail="Database connection unavailable. Please try again later.",
        )

    current_timestamp = datetime.now(UTC)

    try:
        with conn.cursor() as cursor:
            # Step 1: Fetch the previous record
            select_query = sql.SQL("""
                    SELECT * FROM {}.{}
                    WHERE {} = %s
                """).format(
                sql.Identifier(schema_name),
                sql.Identifier(table_name),
                sql.Identifier(key_column),
            )

            cursor.execute(select_query, [row_key])
            previous_row = cursor.fetchone()

            if previous_row is None:
                raise HTTPException(
                    status_code=404,
                    detail=f"No row found with {key_column} = '{row_key}'.",
                )

            if cursor.description is None:
                colnames = []
            else:
                colnames = [d[0] for d in cursor.description]

            previous_record = dict(zip(colnames, previous_row))

            # Convert empty strings to None to avoid PostgreSQL type errors
            previous_record = {k: (None if v == "" else v) for k, v in previous_record.items()}

            # Step 2: Update the previous record to close it
            update_query = sql.SQL("""
                    UPDATE {}.{}
                    SET _record_end_date_ = %s, _current_ = %s
                    WHERE {} = %s
                """).format(
                sql.Identifier(schema_name),
                sql.Identifier(table_name),
                sql.Identifier(key_column),
            )

            cursor.execute(update_query, [current_timestamp, False, row_key])

            # Step 3: Create new record with delete action
            new_record = previous_record.copy()

            # Set metadata fields for new record
            new_record["_status_"] = "published"
            new_record["_action_"] = "delete"
            new_record["_current_"] = False
            new_record["_record_start_date_"] = current_timestamp
            new_record["_record_end_date_"] = datetime(
                9999, 12, 31, 23, 59, 59, 999999, tzinfo=UTC
            )
            new_record["_last_modified_by_"] = user.get("username", "unknown")
            new_record["_last_modified_on_"] = current_timestamp

            # Remove the primary key so a new one is generated
            if key_column in new_record:
                del new_record[key_column]

            insert_columns = list(new_record.keys())
            insert_values = list(new_record.values())

            insert_query = sql.SQL("""
                    INSERT INTO {}.{} ({})
                    VALUES ({})
                    RETURNING *
                """).format(
                sql.Identifier(schema_name),
                sql.Identifier(table_name),
                sql.SQL(", ").join(sql.Identifier(col) for col in insert_columns),
                sql.SQL(", ").join(sql.Placeholder() for _ in insert_values),
            )

            cursor.execute(insert_query, insert_values)
            row = cursor.fetchone()

            if row is None:
                raise HTTPException(
                    status_code=500,
                    detail="Insert succeeded but no row was returned.",
                )

            if cursor.description is None:
                colnames = []
            else:
                colnames = [d[0] for d in cursor.description]

            result = dict(zip(colnames, row))

            return {
                "status": "success",
                "message": "Record deleted successfully.",
                "data": result,
            }
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Database query failed")
        raise HTTPException(status_code=500, detail="Database query failed") from e
