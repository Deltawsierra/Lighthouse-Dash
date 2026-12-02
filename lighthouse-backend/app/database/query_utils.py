from psycopg.sql import SQL, Identifier, Placeholder


def insert_record_query(
    schema: str,
    table: str,
    columns: tuple | list,
    returning: bool = False,
    return_cols: tuple | list = None,
):
    """Creates a properly formatted insert query."""
    query = SQL("INSERT INTO {table} ({columns}) VALUES ({placeholder})").format(
        table=Identifier(schema, table),
        columns=SQL(", ").join(Identifier(col) for col in columns),
        placeholder=SQL(", ").join(Placeholder(col) for col in columns),  # %(col)s named params
    )

    if returning:
        if not return_cols:
            return_cols = columns

        query += SQL("\nRETURNING {return_cols}").format(
            return_cols=SQL(", ").join(Identifier(col) for col in return_cols)
        )

    return query


def update_record_query(
    schema: str,
    table: str,
    columns: tuple | list,
    key_column: str,
    returning: bool = False,
    return_cols: tuple | list = None,
):
    """Creates a properly formatted update query matching a single record on its key column.

    All provided columns except the key column are set from named params (%(col)s). The key
    column value is bound from the param of the same name.
    """
    set_columns = [col for col in columns if col != key_column]
    query = SQL("UPDATE {table} SET {assignments} WHERE {key} = {key_placeholder}").format(
        table=Identifier(schema, table),
        assignments=SQL(", ").join(
            SQL("{} = {}").format(Identifier(col), Placeholder(col)) for col in set_columns
        ),
        key=Identifier(key_column),
        key_placeholder=Placeholder(key_column),
    )

    if returning:
        if not return_cols:
            return_cols = columns

        query += SQL("\nRETURNING {return_cols}").format(
            return_cols=SQL(", ").join(Identifier(col) for col in return_cols)
        )

    return query


def lock_record_query(schema, table, columns, key_col):
    """Creates a query for locking a record prior to an update."""
    return SQL("""
        SELECT {columns}
        FROM {lookup_table}
        WHERE {key_col} = {key}
        FOR UPDATE
    """).format(
        columns=SQL(", ").join(Identifier(c) for c in columns),
        lookup_table=Identifier(schema, table),
        key_col=Identifier(key_col),
        key=Placeholder(key_col),
    )


def close_scd2_record_query(
    schema: str, table: str, record_key_col: str, skip_duplicates: bool = False
):
    query = SQL("""
        UPDATE {table}
        SET record_end_dttm = %(record_end_dttm)s, current_ind = FALSE
        WHERE {key_col} = {key}
            AND current_ind
    """).format(
        table=Identifier(schema, table),
        key_col=Identifier(record_key_col),
        key=Placeholder(record_key_col),
    )

    if skip_duplicates:
        query = query + SQL("\nAND record_hash IS DISTINCT FROM %(record_hash)s")

    return query


def delete_record_query(schema: str, table: str, record_key_col: str):
    return SQL("DELETE FROM {table} WHERE {key_col} = {key}").format(
        table=Identifier(schema, table),
        key_col=Identifier(record_key_col),
        key=Placeholder(record_key_col),
    )
