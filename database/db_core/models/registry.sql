-- Lighthouse RDM registry tables

-- REGISTRY TABLES

-- Lookup schema registry

CREATE TABLE IF NOT EXISTS registry.lookup_schema (
    schema_name TEXT NOT NULL PRIMARY KEY,
    schema_desc TEXT
);

-- Lookup table registry
CREATE TABLE IF NOT EXISTS registry.lookup_table (
    schema_name TEXT NOT NULL REFERENCES registry.lookup_schema (schema_name),
    table_name TEXT NOT NULL,
    table_desc TEXT,
    business_columns TEXT[] NOT NULL,
    primary_code_column TEXT NOT NULL,
    primary_decode_column TEXT NOT NULL,
    history_table_name TEXT NOT NULL,
    PRIMARY KEY (schema_name, table_name),
    CONSTRAINT ck_registry_lookup_table_min_columns CHECK (array_length(business_columns, 1) >= 2),
    CONSTRAINT ck_registry_lookup_table_primary_code CHECK (primary_code_column = ANY(business_columns)),
    CONSTRAINT ck_registry_lookup_table_primary_decode CHECK (primary_decode_column = ANY(business_columns)),
    CONSTRAINT ck_registry_lookup_table_distinct_code_decode CHECK (primary_code_column <> primary_decode_column)
);

-- Codeset registry
CREATE TABLE IF NOT EXISTS registry.codeset (
    codeset_name TEXT PRIMARY KEY,
    codeset_desc TEXT,
    standard_lookup_ind BOOLEAN NOT NULL,
    lookup_schema TEXT REFERENCES registry.lookup_schema (schema_name),
    lookup_table TEXT,
    mapping_table TEXT NOT NULL,
    CONSTRAINT fk_registry_codeset_lookup_table
        FOREIGN KEY (lookup_schema, lookup_table)
        REFERENCES registry.lookup_table (schema_name, table_name),
    CONSTRAINT ck_registry_codeset_standard_lookup CHECK (
        NOT standard_lookup_ind 
        OR (lookup_schema IS NOT NULL AND lookup_table IS NOT NULL)
    )
);

CREATE INDEX IF NOT EXISTS idx_registry_codeset_lookup_table ON registry.codeset (lookup_schema, lookup_table);

-- Relationship registry
CREATE TABLE IF NOT EXISTS registry.relationship (
    relationship_sk BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_schema TEXT NOT NULL REFERENCES registry.lookup_schema (schema_name),
    source_table TEXT NOT NULL,
    source_column TEXT NOT NULL,
    target_schema TEXT NOT NULL REFERENCES registry.lookup_schema (schema_name),
    target_table TEXT NOT NULL,
    target_codesets TEXT[] NOT NULL,
    display_columns JSONB NOT NULL,
    CONSTRAINT uq_registry_relationship_bk UNIQUE (source_schema, source_table, source_column),
    CONSTRAINT ck_registry_relationship_min_codesets CHECK (array_length(target_codesets, 1) > 0),
    CONSTRAINT fk_relationship_source_table
        FOREIGN KEY (source_schema, source_table)
        REFERENCES registry.lookup_table (schema_name, table_name),
    CONSTRAINT fk_relationship_target_table
        FOREIGN KEY (target_schema, target_table)
        REFERENCES registry.lookup_table (schema_name, table_name)
);

CREATE INDEX IF NOT EXISTS idx_registry_relationship_source ON registry.relationship (source_schema, source_table, source_column);
CREATE INDEX IF NOT EXISTS idx_registry_relationship_target ON registry.relationship (target_schema, target_table);
