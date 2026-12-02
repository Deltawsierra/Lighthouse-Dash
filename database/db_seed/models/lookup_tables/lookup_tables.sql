-- Domains: general; codesets: source_system
CREATE TABLE IF NOT EXISTS reference.lkp_source_system (
    lookup_hk VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    codeset_name TEXT NOT NULL,
    source_system_cd TEXT NOT NULL,
    source_system_name TEXT NOT NULL,
    source_system_type TEXT,
    source_system_desc TEXT,
    CONSTRAINT pk_lkp_source_system PRIMARY KEY (lookup_hk),
    CONSTRAINT uq_lkp_source_system_bk UNIQUE (codeset_name, source_system_cd)
);

CREATE INDEX IF NOT EXISTS idx_lkp_source_system_codeset_name ON reference.lkp_source_system (codeset_name);

CREATE TABLE IF NOT EXISTS reference.hist_lkp_source_system (
    historic_record_sk BIGINT GENERATED ALWAYS AS IDENTITY,
    lookup_hk VARCHAR(64) NOT NULL,
    record_hash VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    record_end_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    current_ind BOOLEAN NOT NULL,
    deleted_ind BOOLEAN NOT NULL,
    codeset_name TEXT NOT NULL,
    source_system_cd TEXT NOT NULL,
    source_system_name TEXT NOT NULL,
    source_system_type TEXT,
    source_system_desc TEXT,
    CONSTRAINT pk_hist_lkp_source_system PRIMARY KEY (historic_record_sk),
    CONSTRAINT uq_hist_lkp_source_system_version UNIQUE (lookup_hk, record_start_dttm),
    CONSTRAINT ck_hist_lkp_source_system_period CHECK (record_end_dttm > record_start_dttm)
);

CREATE INDEX IF NOT EXISTS idx_hist_lkp_source_system_lookup_period ON reference.hist_lkp_source_system (lookup_hk, record_start_dttm, record_end_dttm);
CREATE UNIQUE INDEX IF NOT EXISTS ux_hist_lkp_source_system_one_active ON reference.hist_lkp_source_system (lookup_hk) WHERE current_ind;

-- Domains: claim; codesets: situs_type
CREATE TABLE IF NOT EXISTS reference.lkp_situs_type (
    lookup_hk VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    codeset_name TEXT NOT NULL,
    situs_type_cd TEXT NOT NULL,
    situs_type_name TEXT NOT NULL,
    CONSTRAINT pk_lkp_situs_type PRIMARY KEY (lookup_hk),
    CONSTRAINT uq_lkp_situs_type_bk UNIQUE (codeset_name, situs_type_cd)
);

CREATE INDEX IF NOT EXISTS idx_lkp_situs_type_codeset_name ON reference.lkp_situs_type (codeset_name);

CREATE TABLE IF NOT EXISTS reference.hist_lkp_situs_type (
    historic_record_sk BIGINT GENERATED ALWAYS AS IDENTITY,
    lookup_hk VARCHAR(64) NOT NULL,
    record_hash VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    record_end_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    current_ind BOOLEAN NOT NULL,
    deleted_ind BOOLEAN NOT NULL,
    codeset_name TEXT NOT NULL,
    situs_type_cd TEXT NOT NULL,
    situs_type_name TEXT NOT NULL,
    CONSTRAINT pk_hist_lkp_situs_type PRIMARY KEY (historic_record_sk),
    CONSTRAINT uq_hist_lkp_situs_type_version UNIQUE (lookup_hk, record_start_dttm),
    CONSTRAINT ck_hist_lkp_situs_type_period CHECK (record_end_dttm > record_start_dttm)
);

CREATE INDEX IF NOT EXISTS idx_hist_lkp_situs_type_lookup_period ON reference.hist_lkp_situs_type (lookup_hk, record_start_dttm, record_end_dttm);
CREATE UNIQUE INDEX IF NOT EXISTS ux_hist_lkp_situs_type_one_active ON reference.hist_lkp_situs_type (lookup_hk) WHERE current_ind;
