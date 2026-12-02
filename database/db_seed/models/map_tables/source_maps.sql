CREATE TABLE IF NOT EXISTS reference.source_reference_map (
    mapping_record_sk BIGINT GENERATED ALWAYS AS IDENTITY,
    source_reference_hk VARCHAR(64) NOT NULL,
    record_hash VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    record_end_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    current_ind BOOLEAN NOT NULL,
    deleted_ind BOOLEAN NOT NULL,
    codeset_name TEXT NOT NULL,
    record_source_name TEXT NOT NULL,
    source_reference_cd TEXT NOT NULL,
    source_reference_name TEXT,
    standard_lookup_hk VARCHAR(64),
    mapping_notes TEXT,
    CONSTRAINT pk_source_reference_map PRIMARY KEY (mapping_record_sk),
    CONSTRAINT uq_source_reference_map_version UNIQUE
        (source_reference_hk, record_start_dttm),
    CONSTRAINT ck_source_reference_map_period CHECK
        (record_end_dttm > record_start_dttm),
    CONSTRAINT ck_source_reference_map_active_resolved CHECK
        (NOT current_ind OR standard_lookup_hk IS NOT NULL)
);

CREATE INDEX IF NOT EXISTS idx_source_reference_map_standard_lookup
    ON reference.source_reference_map (standard_lookup_hk);
CREATE INDEX IF NOT EXISTS idx_source_reference_map_source_lookup
    ON reference.source_reference_map
       (codeset_name, record_source_name, source_reference_cd,
        record_start_dttm, record_end_dttm);
CREATE UNIQUE INDEX IF NOT EXISTS ux_source_reference_map_one_active
    ON reference.source_reference_map
       (codeset_name, record_source_name, source_reference_cd)
    WHERE current_ind;

COMMENT ON COLUMN reference.source_reference_map.standard_lookup_hk IS
'Polymorphic reference resolved by codeset_name to the applicable rdm lookup table; no single PostgreSQL FK can represent this relationship.';
