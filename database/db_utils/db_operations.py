"""Database management functions for performing data loads for Lighthouse RDM data tables."""

from datetime import datetime, UTC
import pandas as pd
import psycopg
from psycopg import sql


def copy_rows(
    conn: psycopg.Connection,
    table: str | tuple,
    df: pd.DataFrame,
    truncate: bool = False,
) -> int:
    """Bulk-copy a DataFrame into a table, optionally truncating first."""
    if isinstance(table, str):
        target = sql.Identifier(table)
    elif isinstance(table, tuple):
        target = sql.Identifier(*table)
    else:
        raise ValueError(
            f"Unsupported type for table parameter. Expected either str or tuple, but received {type(table)}."
        )

    statement = sql.SQL("COPY {table} ({columns}) FROM STDIN").format(
        table=target,
        columns=sql.SQL(", ").join(sql.Identifier(col) for col in df.columns),
    )

    with conn.cursor() as cur:
        with conn.transaction():
            if truncate:
                cur.execute(sql.SQL("TRUNCATE TABLE {table}").format(table=target))
            with cur.copy(statement) as copy:
                for row in df.itertuples(index=False, name=None):
                    copy.write_row(row)
        copied_rows = cur.rowcount

    return copied_rows


def upsert_rows(
    conn: psycopg.Connection,
    table: str | tuple,
    df: pd.DataFrame,
    match_cols: list[str],
) -> int:
    """Upsert dataframe records into a table"""
    # Validation
    if isinstance(table, str):
        target = sql.Identifier(table)
    elif isinstance(table, tuple):
        target = sql.Identifier(*table)
    else:
        raise ValueError(
            f"Unsupported type for table parameter. Expected either str or tuple, but received {type(table)}."
        )

    if not match_cols:
        raise ValueError(
            "match_cols must contain at least one column to use as the conflict target."
        )
    elif not isinstance(match_cols, list):
        raise ValueError(f"match_cols expected a list but received {type(match_cols)}.")

    missing = [col for col in match_cols if col not in df.columns]
    if missing:
        raise ValueError(f"DataFrame is missing match column(s): {missing}")

    if df.empty:
        print("Dataframe is empty. No rows inserted.")
        return 0

    # Generate update assignments statement
    update_cols = [col for col in df.columns if col not in match_cols]
    if update_cols:
        conflict_action = sql.SQL("DO UPDATE SET {assignments}").format(
            assignments=sql.SQL(", ").join(
                sql.SQL("{col} = EXCLUDED.{col}").format(col=sql.Identifier(col))
                for col in update_cols
            )
        )
    else:
        conflict_action = sql.SQL("DO NOTHING")

    # Define upsert query
    upsert_query = sql.SQL("""
        INSERT INTO {table} ({columns})
        VALUES ({placeholders})
        ON CONFLICT ({conflict_cols}) {conflict_action};
    """).format(
        table=target,
        columns=sql.SQL(", ").join(sql.Identifier(col) for col in df.columns),
        placeholders=sql.SQL(", ").join(sql.Placeholder() * len(df.columns)),
        conflict_cols=sql.SQL(", ").join(sql.Identifier(col) for col in match_cols),
        conflict_action=conflict_action,
    )

    rows = list(df.itertuples(index=False, name=None))

    # Execute query
    with conn.cursor() as cur:
        with conn.transaction():
            cur.executemany(upsert_query, rows)
        affected_records = cur.rowcount

    return affected_records


def merge_df_scd1(
    conn: psycopg.Connection,
    schema: str,
    table: str,
    df: pd.DataFrame,
    bk: str,
    match_cols: list = None,
) -> tuple[int, int]:
    """Merge a dataframe into an SCD1 (current-state) modeled table.

    Rows whose business key (bk) already exists in the target are updated in place when any of
    their other columns differ; rows with a new business key are inserted. Returns a tuple of
    (inserted, updated) row counts.
    """
    with conn.cursor() as cur:
        with conn.transaction():
            staging = sql.Identifier(f"stg_{table}")
            target = sql.Identifier(schema, table)

            update_cols = [col for col in df.columns if col != bk]
            staging_cols = sql.SQL(", ").join(sql.Identifier(col) for col in df.columns)
            if not match_cols:
                match_cols = update_cols

            # Create staging table
            staging_table_query = sql.SQL("""
                CREATE TEMP TABLE {staging_table}
                ON COMMIT DROP
                AS SELECT {columns} FROM {base_table}
                WITH NO DATA;
            """).format(staging_table=staging, base_table=target, columns=staging_cols)
            cur.execute(staging_table_query)

            written = copy_rows(conn, table=f"stg_{table}", df=df, truncate=True)
            print(f"Created staging table {staging.as_string()} with {written} rows.")

            # Update existing records that have changed
            updated = 0
            if update_cols:
                update_query = sql.SQL("""
                    UPDATE {target_table} target
                    SET {assignments}
                    FROM {source_table} source
                    WHERE {target_bk} = {source_bk}
                        AND ROW({target_cols}) IS DISTINCT FROM ROW({source_cols});
                """).format(
                    target_table=target,
                    assignments=sql.SQL(", ").join(
                        sql.SQL("{col} = {source_col}").format(
                            col=sql.Identifier(col), source_col=sql.Identifier("source", col)
                        )
                        for col in update_cols
                    ),
                    source_table=staging,
                    target_bk=sql.Identifier("target", bk),
                    source_bk=sql.Identifier("source", bk),
                    target_cols=sql.SQL(", ").join(
                        sql.Identifier("target", col) for col in match_cols
                    ),
                    source_cols=sql.SQL(", ").join(
                        sql.Identifier("source", col) for col in match_cols
                    ),
                )
                cur.execute(update_query)
                updated = cur.rowcount
            print(f"Updated {updated} existing records for {target.as_string()}.")

            # Insert new records
            target_cols = sql.SQL(", ").join(sql.Identifier(col) for col in df.columns)
            source_cols = sql.SQL(", ").join(sql.Identifier("source", col) for col in df.columns)

            insert_query = sql.SQL("""
                INSERT INTO {target_table} ({target_cols})
                SELECT {source_cols}
                FROM {source_table} source
                LEFT JOIN {target_table} target
                    ON {target_bk} = {source_bk}
                WHERE {target_bk} IS NULL;
            """).format(
                target_table=target,
                target_cols=target_cols,
                source_table=staging,
                source_cols=source_cols,
                target_bk=sql.Identifier("target", bk),
                source_bk=sql.Identifier("source", bk),
            )
            cur.execute(insert_query)
            inserted = cur.rowcount
            print(f"Inserted {inserted} new records for {target.as_string()}.")

            return inserted, updated


def merge_df_scd2(
    conn: psycopg.Connection, schema: str, table: str, df: pd.DataFrame, bk: str
) -> tuple[int, int]:
    """Merge a dataframe into an SCD2 modeled table."""
    with conn.cursor() as cur:
        with conn.transaction():
            current_dttm = datetime.now(UTC)
            max_dttm = datetime.max

            staging = sql.Identifier(f"stg_{table}")
            target = sql.Identifier(schema, table)

            scd2_cols = ["record_start_dttm", "record_end_dttm", "current_ind"]
            base_cols = [col for col in df.columns if col not in scd2_cols]
            staging_cols = sql.SQL(", ").join(sql.Identifier(col) for col in base_cols)

            # Create staging table
            staging_table_query = sql.SQL("""
                CREATE TEMP TABLE {staging_table}
                ON COMMIT DROP
                AS SELECT {columns} FROM {base_table} 
                WITH NO DATA;
            """).format(staging_table=staging, base_table=target, columns=staging_cols)
            cur.execute(staging_table_query)

            written = copy_rows(conn, table=f"stg_{table}", df=df[base_cols], truncate=True)
            print(f"Created staging table {staging.as_string()} with {written} rows.")

            # Expire existing active records
            update_query = sql.SQL("""
                UPDATE {target_table} target
                SET 
                    record_end_dttm = {current_dttm}, 
                    current_ind = FALSE
                FROM {source_table} source
                WHERE {target_bk} = {source_bk}
                    AND target.current_ind = TRUE
                    AND target.record_hash <> source.record_hash;
            """).format(
                target_table=target,
                target_bk=sql.Identifier("target", bk),
                source_table=staging,
                source_bk=sql.Identifier("source", bk),
                current_dttm=sql.Literal(current_dttm),
            )
            cur.execute(update_query)
            updated = cur.rowcount
            print(f"Closed {updated} active records for {target.as_string()}.")

            # Insert new records
            target_cols = sql.SQL(", ").join(
                sql.Identifier(col) for col in (base_cols + scd2_cols)
            )
            source_cols = sql.SQL(", ").join(sql.Identifier("source", col) for col in base_cols)

            insert_query = sql.SQL("""
                INSERT INTO {target_table} ({target_cols})
                SELECT 
                    {source_cols},
                    {current_dttm} AS record_start_dttm,
                    {max_dttm} AS record_end_dttm,
                    TRUE AS current_ind
                FROM {source_table} source
                LEFT JOIN {target_table} target
                    ON {target_bk} = {source_bk}
                    AND target.current_ind = TRUE
                WHERE {target_bk} IS NULL
                    OR target.record_hash <> source.record_hash;
            """).format(
                target_table=target,
                target_cols=target_cols,
                target_bk=sql.Identifier("target", bk),
                source_table=staging,
                source_cols=source_cols,
                source_bk=sql.Identifier("source", bk),
                current_dttm=sql.Literal(current_dttm),
                max_dttm=sql.Literal(max_dttm),
            )
            cur.execute(insert_query)
            inserted = cur.rowcount
            print(f"Inserted {inserted} new records for {target.as_string()}.")

            return inserted, updated
