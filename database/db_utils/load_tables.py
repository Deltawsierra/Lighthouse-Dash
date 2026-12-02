"""Wrapper functions for performing data loads for Lighthouse RDM data tables."""

from collections.abc import Sequence
from datetime import datetime, UTC
import hashlib

import psycopg
import pandas as pd
import numpy as np

import db_utils.db_operations as db

# Global defaults
DEFAULT_LOAD_USER = "__system__"
DEFAULT_RECORD_CD = "UNMAPPED"

# Hashing defaults
HASH_NULL_SENTINEL = "\x1a"  # ascii substitute character; chr(26) in postgres
HASH_FIELD_SEPARATOR = "\x1f"  # ascii unit separator character; chr(31) in postgres


def fill_defaults(df, defaults, inplace=False):
    if not inplace:
        df = df.copy()
    with pd.option_context("future.no_silent_downcasting", True):
        for key, value in defaults.items():
            if key in df.columns:
                df[key] = df[key].fillna(value)
            else:
                df[key] = value
    return df


def gen_hash_input(
    values: Sequence,
    null_sentinel: str = HASH_NULL_SENTINEL,
    sep: str = HASH_FIELD_SEPARATOR,
    upper: bool = False,
) -> str:
    """Generate the hash input string for a sequence of values according to hash
    canonicalization standards.

    Values are cleaned by trimming excess whitespace, replacing nulls with the null sentinel,
    and optionally converting to upper case. Values are then joined on the defined separator
    and returned as a string.
    """
    cleaned = []
    for value in values:
        # Trim whitespace
        text = "" if value is None or pd.isna(value) else str(value).strip()

        # Optionally convert to upper case
        if upper:
            text = text.upper()

        cleaned.append(text if text else null_sentinel)

    return sep.join(cleaned).encode("utf-8")


def hash_values(*values: Sequence) -> str:
    """Return a SHA-256 hash for one or more values.

    Generates the canonicalized hash input for the provided values and then produces a
    64-character SHA-256 hash.
    """
    return hashlib.sha256(gen_hash_input(values)).hexdigest()


def upload_source_reference_map(
    df: pd.DataFrame,
    conn: psycopg.Connection,
    schema: str,
    table: str,
    truncate: bool = False,
    modified_by_user_id: str = DEFAULT_LOAD_USER,
    published_by_user_id: str = DEFAULT_LOAD_USER,
    record_start_dttm=datetime.now(UTC),
    record_end_dttm=datetime.max,
    deleted_ind=False,
    current_ind=True,
):
    """Validate, cleanse, and load values into a source reference map table from a csv file."""
    # validate dataframe structure
    allowed_fields = {
        "modified_by_user_id",
        "published_by_user_id",
        "record_start_dttm",
        "record_end_dttm",
        "current_ind",
        "deleted_ind",
        "codeset_name",
        "record_source_name",
        "source_reference_cd",
        "source_reference_name",
        "standard_lookup",
        "mapping_notes",
    }

    required_fields = {
        "codeset_name",
        "record_source_name",
        "source_reference_cd",
        "source_reference_name",
        "standard_lookup",
    }

    provided_fields = set(df.columns)

    if not required_fields.issubset(provided_fields):
        missing = required_fields.difference(provided_fields)
        print(
            f"WARNING: Failed to upload values for {schema}.{table}. Missing required fields:",
            ", ".join(missing),
        )
        return

    if not provided_fields.issubset(allowed_fields):
        extra = provided_fields.difference(allowed_fields)
        print(
            f"WARNING: Failed to upload values for {schema}.{table}. Extra fields provided:",
            ", ".join(extra),
        )
        return

    # Fill in default values
    defaults = {
        "modified_by_user_id": modified_by_user_id,
        "published_by_user_id": published_by_user_id,
        "record_start_dttm": record_start_dttm,
        "record_end_dttm": record_end_dttm,
        "current_ind": current_ind,
        "deleted_ind": deleted_ind,
        "standard_lookup": DEFAULT_RECORD_CD,
    }

    df = fill_defaults(df, defaults)

    # Compute hash keys
    business_keys = ["codeset_name", "record_source_name", "source_reference_cd"]
    hash_key = "source_reference_hk"
    df[hash_key] = df[business_keys].apply(lambda row: hash_values(*row), axis=1)

    srm_lookup_hk_columns = ["codeset_name", "standard_lookup"]
    df["standard_lookup_hk"] = df[srm_lookup_hk_columns].apply(
        lambda row: hash_values(*row), axis=1
    )
    df = df.drop(columns="standard_lookup")

    # Record hash must be computed second as it relies on prior hashes
    srm_record_hash_columns = [
        "source_reference_name",
        "standard_lookup_hk",
        "mapping_notes",
    ]
    df["record_hash"] = df[srm_record_hash_columns].apply(lambda row: hash_values(*row), axis=1)

    # Order columns; mapping_sk is ommitted since it's generated by the database.
    ordered_columns = [
        "source_reference_hk",
        "record_hash",
        "modified_by_user_id",
        "published_by_user_id",
        "record_start_dttm",
        "record_end_dttm",
        "current_ind",
        "deleted_ind",
        "codeset_name",
        "record_source_name",
        "source_reference_cd",
        "source_reference_name",
        "standard_lookup_hk",
        "mapping_notes",
    ]
    df = df[ordered_columns].replace({np.nan: None})

    # Load values
    if truncate:
        written = db.copy_rows(conn=conn, table=(schema, table), df=df, truncate=truncate)
        print(f"Successfully wrote {written} rows to {schema}.{table}")
    else:
        db.merge_df_scd2(conn=conn, schema=schema, table=table, df=df, bk=hash_key)


def upload_lookup_table(
    df: pd.DataFrame,
    conn: psycopg.Connection,
    schema: str,
    table: str,
    primary_code: str,
    primary_decode: str,
    truncate: bool = False,
    load_history: bool = True,
    modified_by_user_id: str = DEFAULT_LOAD_USER,
    published_by_user_id: str = DEFAULT_LOAD_USER,
    record_start_dttm=datetime.now(UTC),
):
    # Validate dataframe strcuture
    required_fields = {
        "codeset_name",
        primary_code,
        primary_decode,
    }

    prohibited_fields = {
        "lookup_hk",
    }

    provided_fields = set(df.columns)

    if not required_fields.issubset(provided_fields):
        missing = required_fields.difference(provided_fields)
        print(
            f"WARNING: Failed to upload values for {schema}.{table}. Missing required fields:",
            ", ".join(missing),
        )
        return

    # TODO: validate required fields are fully filled in

    if not provided_fields.isdisjoint(prohibited_fields):
        prohibited = provided_fields.intersection(prohibited_fields)
        print(
            f"WARNING: Failed to upload values for {schema}.{table}. Prohibited fields provided:",
            ", ".join(prohibited),
        )
        return

    # Fill-in default values
    defaults = {
        "modified_by_user_id": modified_by_user_id,
        "published_by_user_id": published_by_user_id,
        "record_start_dttm": record_start_dttm,
    }

    df = fill_defaults(df, defaults)

    # Compute hash keys
    business_keys = ["codeset_name", primary_code]
    df["lookup_hk"] = df[business_keys].apply(lambda row: hash_values(*row), axis=1)

    # Move known columns to the front followed by additional business columns in the order provided
    ordered_columns = [
        "lookup_hk",
        "modified_by_user_id",
        "published_by_user_id",
        "record_start_dttm",
        "codeset_name",
        primary_code,
        primary_decode,
    ]
    extra_meta_columns = [
        "record_end_dttm",
        "current_ind",
        "deleted_ind",
    ]

    lkp_df = df[
        ordered_columns
        + [
            col
            for col in df.columns
            if (col not in ordered_columns and col not in extra_meta_columns)
        ]
    ].replace({np.nan: None})

    # TODO: Have this handle dereferencing relationships too

    # Load values
    if truncate:
        written = db.copy_rows(conn=conn, table=(schema, table), df=lkp_df, truncate=truncate)
        print(f"Successfully wrote {written} rows to {schema}.{table}")
    else:
        match_cols = [col for col in lkp_df.columns if col not in defaults]
        inserted, updated = db.merge_df_scd1(
            conn=conn, schema=schema, table=table, df=lkp_df, bk="lookup_hk", match_cols=match_cols
        )
        print(f"Successfully wrote {inserted + updated} rows to {schema}.{table}")

    # Load history
    if load_history:
        print(f"Loading history table for {schema}.{table}")

        upload_history_table(
            df,
            conn,
            schema=schema,
            table=f"hist_{table}",
            primary_code=primary_code,
            primary_decode=primary_decode,
            truncate=truncate,
            gen_lookup_hk=False,
        )


def upload_history_table(
    df: pd.DataFrame,
    conn: psycopg.Connection,
    schema: str,
    table: str,
    primary_code: str,
    primary_decode: str,
    truncate: bool = False,
    gen_lookup_hk: bool = True,
    modified_by_user_id: str = DEFAULT_LOAD_USER,
    published_by_user_id: str = DEFAULT_LOAD_USER,
    record_start_dttm=datetime.now(UTC),
    record_end_dttm=datetime.max,
    deleted_ind=False,
    current_ind=True,
):
    """Validate, cleanse, and load values into a historic lookup table from a csv file."""

    # Validate dataframe strcuture
    required_fields = {
        "codeset_name",
        primary_code,
        primary_decode,
    }

    prohibited_fields = {
        "historic_record_sk",
        "record_hash",
    }

    if gen_lookup_hk:
        prohibited_fields.add("lookup_hk")
    else:
        required_fields.add("lookup_hk")

    provided_fields = set(df.columns)

    if not required_fields.issubset(provided_fields):
        missing = required_fields.difference(provided_fields)
        print(
            f"WARNING: Failed to upload values for {schema}.{table}. Missing required fields:",
            ", ".join(missing),
        )
        return

    if not provided_fields.isdisjoint(prohibited_fields):
        prohibited = provided_fields.intersection(prohibited_fields)
        print(
            f"WARNING: Failed to upload values for {schema}.{table}. Prohibited fields provided:",
            ", ".join(prohibited),
        )
        return

    # Fill-in default values
    defaults = {
        "modified_by_user_id": modified_by_user_id,
        "published_by_user_id": published_by_user_id,
        "record_start_dttm": record_start_dttm,
        "record_end_dttm": record_end_dttm,
        "current_ind": current_ind,
        "deleted_ind": deleted_ind,
    }

    df = fill_defaults(df, defaults)

    # Compute hash keys
    business_keys = ["codeset_name", primary_code]
    hash_key = "lookup_hk"
    if gen_lookup_hk:
        df[hash_key] = df[business_keys].apply(lambda row: hash_values(*row), axis=1)

    metadata_columns = [
        "modified_by_user_id",
        "published_by_user_id",
        "record_start_dttm",
        "record_end_dttm",
        "current_ind",
        "deleted_ind",
    ]

    hashdiff_exclusions = [hash_key] + metadata_columns + business_keys
    record_hash_df = df.drop(hashdiff_exclusions, axis=1)
    df["record_hash"] = record_hash_df.apply(lambda row: hash_values(*row), axis=1)

    # Move know columns to the front followed by additional business columns in the order provided
    ordered_columns = [
        "lookup_hk",
        "record_hash",
        "modified_by_user_id",
        "published_by_user_id",
        "record_start_dttm",
        "record_end_dttm",
        "current_ind",
        "deleted_ind",
        "codeset_name",
        primary_code,
        primary_decode,
    ]

    df = df[ordered_columns + [col for col in df.columns if col not in ordered_columns]].replace(
        {np.nan: None}
    )

    # Load values
    if truncate:
        written = db.copy_rows(conn=conn, table=(schema, table), df=df, truncate=truncate)
        print(f"Successfully wrote {written} rows to {schema}.{table}")
    else:
        db.merge_df_scd2(conn=conn, schema=schema, table=table, df=df, bk=hash_key)
