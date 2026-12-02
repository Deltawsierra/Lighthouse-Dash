"""Functions for loading RDM registry item documents into the database."""

import logging
from pathlib import Path

import yaml
import json
from jsonschema import Draft202012Validator
from urllib.parse import urlparse

import requests
import psycopg
from psycopg import sql

from db_utils.lakebase_conn import get_connection_pool

logger = logging.getLogger(__name__)


# Global constants
current_dir = Path(__file__).resolve().parent

REGISTRY_DOC_KINDS = ("lookup-schema", "lookup-table", "codeset")
RDM_YAML_SCHEMA_FILE = current_dir.parent / "db_core" / "registry" / "schemas" / "rdm.schema.yaml"
MAPPING_TABLE_NAME = "source_reference_map"  # Hard coded to enforce uniformity

# Functions


def _get_validator(schema: dict) -> Draft202012Validator:
    """Obtain a validator for the yaml/json schema object.

    The schema must be a single bundled file, references may not be loaded.
    """
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def validate_document(document: dict, schema: dict) -> bool:
    """Validates a yaml document dictionary against a predefined schema.

    Intended for use with rdm.schema.yaml. Each validation error is logged with the path to the
    offending value. Returns True if the document is valid, otherwise False.
    """
    # Validate yaml schema
    validator = _get_validator(schema)
    schema_errors = sorted(validator.iter_errors(document), key=lambda e: list(e.absolute_path))

    kind = document.get("kind") if isinstance(document, dict) else None
    definition = document.get("definition") if isinstance(document, dict) else None
    name = definition.get("name") if isinstance(definition, dict) else None
    label = f"{kind or '<unknown kind>'} '{name or '<unnamed>'}'"

    if schema_errors:
        for error in schema_errors:
            location = "/".join(str(p) for p in error.absolute_path) or "<root>"
            logger.error(f"Schema validation failed for {label} at {location}: {error.message}")

        return False

    # Runtime Validation
    if kind == "lookup-table":
        primary_code = definition.get("primary_code")
        primary_decode = definition.get("primary_decode")
        business_columns = definition.get("business_columns")

        if not any(col.get("name") == primary_code for col in business_columns):
            logger.error(
                f"Schema validation failed for {label}: primary_code must be listed in business_columns",
            )
            return False
        elif not any(col.get("name") == primary_decode for col in business_columns):
            logger.error(
                f"Schema validation failed for {label}: primary_decode must be listed in business_columns",
            )
            return False
        elif primary_code == primary_decode:
            logger.error(
                f"Schema validation failed for {label}: primary_code cannot equal primary_decode"
            )
            return False

    return True


def register_lookup_schema(conn: psycopg.Connection, schema: dict):
    name = schema["name"]
    desc = schema["description"] if "description" in schema else None

    lookup_schema_registry_table = sql.Identifier("registry", "lookup_schema")
    query = sql.SQL("""
        INSERT INTO {table} (schema_name, schema_desc)
        VALUES (%(schema_name)s, %(schema_desc)s)
        ON CONFLICT (schema_name)
        DO UPDATE SET
            schema_desc = EXCLUDED.schema_desc;
    """).format(table=lookup_schema_registry_table)
    params = {"schema_name": name, "schema_desc": desc}

    with conn.cursor() as cur:
        with conn.transaction():
            cur.execute(query, params)
        registered = cur.rowcount

    if registered:
        print(f"Registered lookup schema {name}.")

    return registered


def register_codeset(conn: psycopg.Connection, codeset: dict):
    name = codeset["name"]
    desc = codeset["description"] if "description" in codeset else None
    standardized = True if "standard_lookup" in codeset else False
    lookup_schema = codeset["standard_lookup"]["schema"] if standardized else None
    lookup_table = codeset["standard_lookup"]["table"] if standardized else None
    mapping_table = MAPPING_TABLE_NAME

    codeset_registry_table = sql.Identifier("registry", "codeset")
    query = sql.SQL("""
        INSERT INTO {table} (codeset_name, codeset_desc, standard_lookup_ind, 
            lookup_schema, lookup_table, mapping_table)
        VALUES (%(codeset_name)s, %(codeset_desc)s, %(standard_lookup_ind)s, 
            %(lookup_schema)s, %(lookup_table)s, %(mapping_table)s)
        ON CONFLICT (codeset_name)
        DO UPDATE SET
            codeset_desc = EXCLUDED.codeset_desc,
            standard_lookup_ind = EXCLUDED.standard_lookup_ind,
            lookup_schema = EXCLUDED.lookup_schema,
            lookup_table = EXCLUDED.lookup_table,
            mapping_table = EXCLUDED.mapping_table;
    """).format(table=codeset_registry_table)
    params = {
        "codeset_name": name,
        "codeset_desc": desc,
        "standard_lookup_ind": standardized,
        "lookup_schema": lookup_schema,
        "lookup_table": lookup_table,
        "mapping_table": mapping_table,
    }

    with conn.cursor() as cur:
        with conn.transaction():
            cur.execute(query, params)
        registered = cur.rowcount

    if registered:
        print(f"Registered codeset {name}.")

    return registered


def register_relationship(
    conn: psycopg.Connection, source_schema, source_table, relationship: dict
):
    source_col = relationship["source_column"]
    target_schema = relationship["target"]["schema"]
    target_table = relationship["target"]["table"]
    display_cols = relationship["target"]["display_columns"]
    codesets = [codeset["name"] for codeset in relationship["target"]["codesets"]]

    relationship_registry_table = sql.Identifier("registry", "relationship")
    query = sql.SQL("""
        INSERT INTO {table} (source_schema, source_table, source_column, target_schema, target_table, 
            target_codesets, display_columns)
        VALUES (%(source_schema)s, %(source_table)s, %(source_column)s, %(target_schema)s,
            %(target_table)s, %(target_codesets)s, %(display_columns)s)
        ON CONFLICT (source_schema, source_table, source_column)
        DO UPDATE SET 
            target_schema = EXCLUDED.target_schema,
            target_table = EXCLUDED.target_table,
            target_codesets = EXCLUDED.target_codesets,
            display_columns = EXCLUDED.display_columns;
    """).format(table=relationship_registry_table)
    params = {
        "source_schema": source_schema,
        "source_table": source_table,
        "source_column": source_col,
        "target_schema": target_schema,
        "target_table": target_table,
        "target_codesets": codesets,
        "display_columns": json.dumps(display_cols),
    }

    with conn.cursor() as cur:
        with conn.transaction():
            cur.execute(query, params)
        registered = cur.rowcount

    if registered:
        print(
            f"Registered relationship for {source_schema}.{source_table}.{source_col} -> {target_schema}.{target_table}."
        )

    return registered


def register_lookup_table(conn: psycopg.Connection, lookup_table: dict):
    # Required fields
    name = lookup_table["name"]
    schema = lookup_table["schema"]
    desc = lookup_table["description"] if "description" in lookup_table else None
    columns = [col["name"] for col in lookup_table["business_columns"]]
    primary_code = lookup_table["primary_code"]
    primary_decode = lookup_table["primary_decode"]
    history_table = f"hist_{name.split(".")[-1]}"
    qualified_name = f"{schema}.{name}"

    # Optional fields
    relationships = lookup_table["relationships"] if "relationships" in lookup_table else []
    codesets = lookup_table["codesets"] if "codesets" in lookup_table else []

    lookup_registry_table = sql.Identifier("registry", "lookup_table")
    register_table_query = sql.SQL("""
        INSERT INTO {table} (schema_name, table_name, table_desc, business_columns, primary_code_column, 
            primary_decode_column, history_table_name)
        VALUES (%(schema_name)s, %(table_name)s, %(table_desc)s, %(business_columns)s, 
            %(primary_code_column)s, %(primary_decode_column)s, %(history_table_name)s)
        ON CONFLICT (schema_name, table_name)
        DO UPDATE SET 
            table_desc = EXCLUDED.table_desc, 
            business_columns = EXCLUDED.business_columns,
            primary_code_column = EXCLUDED.primary_code_column,
            primary_decode_column = EXCLUDED.primary_decode_column,
            history_table_name = EXCLUDED.history_table_name;
    """).format(table=lookup_registry_table)
    params = {
        "schema_name": schema,
        "table_name": name,
        "table_desc": desc,
        "business_columns": columns,
        "primary_code_column": primary_code,
        "primary_decode_column": primary_decode,
        "history_table_name": history_table,
    }

    with conn.cursor() as cur:
        with conn.transaction():
            cur.execute(register_table_query, params)

            for relationship in relationships:
                register_relationship(conn, source_table=name, relationship=relationship)

            for codeset in codesets:
                # Verify codeset does not already exist on another table
                existing_table = get_codeset_lookup(conn, codeset["name"])

                if existing_table and existing_table != qualified_name:
                    raise ValueError(
                        f"Codeset {codeset["name"]} already defined for lookup table {existing_table}."
                    )
                else:
                    codeset["standard_lookup"] = {"schema": schema, "table": name}
                    register_codeset(conn, codeset=codeset)

        registered = cur.rowcount

    if registered:
        print(f"Registered lookup table {name}.")

    return registered


def get_codeset_lookup(conn: psycopg.Connection, codeset: str):
    """Obtains the lookup table name for a given codeset.

    Returns None if codeset is not define or no lookup table is declared.
    """
    codeset_registry_table = sql.Identifier("registry", "codeset")
    query = sql.SQL("""
        SELECT lookup_schema, lookup_table FROM {codeset_registry} 
        WHERE codeset_name = %(codeset)s;
    """).format(codeset_registry=codeset_registry_table)
    params = {"codeset": codeset}

    with conn.cursor() as cur:
        cur.execute(query, params)
        result = cur.fetchone()

    return f"{result[0]}.{result[1]}" if result else None


def _load_schema_url(schema_url):
    response = requests.get(schema_url, allow_redirects=True)
    response.raise_for_status()
    return yaml.safe_load(response.text)


def _load_schema_file(schema_path: str):
    with open(schema_path, "r") as file:
        return yaml.safe_load(file)


def _is_url(target: str):
    try:
        parsed = urlparse(target)
        # A valid URL must have a scheme (http, https) and a network location (domain)
        return parsed.scheme in ("http", "https") and parsed.netloc
    except (ValueError, AttributeError):
        return False


def load_schema(schema_ref: str) -> dict:
    if _is_url(schema_ref):
        return _load_schema_url(schema_ref)
    else:
        return _load_schema_file(schema_ref)


def load_documents(yaml_path: str) -> list[dict]:
    with open(yaml_path, "r") as file:
        return list(yaml.safe_load_all(file))


def process_documents(yaml_path: str, schema_ref: str):
    schema = load_schema(schema_ref)

    with open(yaml_path, "r") as file:
        documents = yaml.safe_load_all(file)

        kinds = REGISTRY_DOC_KINDS
        valid_documents = {kind: [] for kind in kinds}
        invalid_documents = []

        for doc in documents:
            valid = validate_document(doc, schema)
            if not valid:
                invalid_documents.append(doc)
            else:
                valid_documents[doc.get("kind")].append(doc)

    return valid_documents, invalid_documents


def apply_registry_docs(yaml_file: str):
    schema_ref = RDM_YAML_SCHEMA_FILE

    valid_documents, invalid_documents = process_documents(yaml_file, schema_ref)

    if invalid_documents:
        print("Received invalid RDM registry yaml documents.")
        raise SystemExit(1)

    # Upload documents
    with get_connection_pool(autocommit=True) as pool:
        with pool.connection() as conn:
            for doc in valid_documents["lookup-schema"]:
                register_lookup_schema(conn, doc["definition"])

            for doc in valid_documents["lookup-table"]:
                register_lookup_table(conn, doc["definition"])

            for doc in valid_documents["codeset"]:
                register_codeset(conn, doc["definition"])
