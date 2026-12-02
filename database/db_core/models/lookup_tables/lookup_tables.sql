-- Lighthouse Reference Data Management physical model

-- CURRENT-STATE LOOKUPS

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

-- Domains: party; codesets: agent_channel
CREATE TABLE IF NOT EXISTS reference.lkp_agent_channel (
    lookup_hk VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    codeset_name TEXT NOT NULL,
    agent_channel_cd TEXT NOT NULL,
    agent_channel_name TEXT NOT NULL,
    CONSTRAINT pk_lkp_agent_channel PRIMARY KEY (lookup_hk),
    CONSTRAINT uq_lkp_agent_channel_bk UNIQUE (codeset_name, agent_channel_cd)
);

CREATE INDEX IF NOT EXISTS idx_lkp_agent_channel_codeset_name ON reference.lkp_agent_channel (codeset_name);

-- Domains: party; codesets: agent_level
CREATE TABLE IF NOT EXISTS reference.lkp_agent_level (
    lookup_hk VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    codeset_name TEXT NOT NULL,
    agent_level_cd TEXT NOT NULL,
    agent_level_name TEXT NOT NULL,
    CONSTRAINT pk_lkp_agent_level PRIMARY KEY (lookup_hk),
    CONSTRAINT uq_lkp_agent_level_bk UNIQUE (codeset_name, agent_level_cd)
);

CREATE INDEX IF NOT EXISTS idx_lkp_agent_level_codeset_name ON reference.lkp_agent_level (codeset_name);

-- Domains: party; codesets: agent_status
CREATE TABLE IF NOT EXISTS reference.lkp_agent_status (
    lookup_hk VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    codeset_name TEXT NOT NULL,
    agent_status_cd TEXT NOT NULL,
    agent_status TEXT NOT NULL,
    CONSTRAINT pk_lkp_agent_status PRIMARY KEY (lookup_hk),
    CONSTRAINT uq_lkp_agent_status_bk UNIQUE (codeset_name, agent_status_cd)
);

CREATE INDEX IF NOT EXISTS idx_lkp_agent_status_codeset_name ON reference.lkp_agent_status (codeset_name);

-- Domains: policy; codesets: billing_frequency
CREATE TABLE IF NOT EXISTS reference.lkp_billing_frequency (
    lookup_hk VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    codeset_name TEXT NOT NULL,
    billing_frequency_cd TEXT NOT NULL,
    billing_frequency_desc TEXT NOT NULL,
    CONSTRAINT pk_lkp_billing_frequency PRIMARY KEY (lookup_hk),
    CONSTRAINT uq_lkp_billing_frequency_bk UNIQUE (codeset_name, billing_frequency_cd)
);

CREATE INDEX IF NOT EXISTS idx_lkp_billing_frequency_codeset_name ON reference.lkp_billing_frequency (codeset_name);

-- Domains: claim; codesets: claim_segment
CREATE TABLE IF NOT EXISTS reference.lkp_claim_segment (
    lookup_hk VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    codeset_name TEXT NOT NULL,
    claim_segment_cd TEXT NOT NULL,
    claim_segment_name TEXT NOT NULL,
    CONSTRAINT pk_lkp_claim_segment PRIMARY KEY (lookup_hk),
    CONSTRAINT uq_lkp_claim_segment_bk UNIQUE (codeset_name, claim_segment_cd)
);

CREATE INDEX IF NOT EXISTS idx_lkp_claim_segment_codeset_name ON reference.lkp_claim_segment (codeset_name);

-- Domains: claim; codesets: claim_diary_event
CREATE TABLE IF NOT EXISTS reference.lkp_claims_diary_event (
    lookup_hk VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    codeset_name TEXT NOT NULL,
    diary_event_cd TEXT NOT NULL,
    diary_event_name TEXT NOT NULL,
    CONSTRAINT pk_lkp_claims_diary_event PRIMARY KEY (lookup_hk),
    CONSTRAINT uq_lkp_claims_diary_event_bk UNIQUE (codeset_name, diary_event_cd)
);

CREATE INDEX IF NOT EXISTS idx_lkp_claims_diary_event_codeset_name ON reference.lkp_claims_diary_event (codeset_name);

-- Domains: party; codesets: company
CREATE TABLE IF NOT EXISTS reference.lkp_company (
    lookup_hk VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    codeset_name TEXT NOT NULL,
    company_cd TEXT NOT NULL,
    company_name TEXT NOT NULL,
    company_common_name TEXT,
    parent_company_key VARCHAR(64),
    CONSTRAINT pk_lkp_company PRIMARY KEY (lookup_hk),
    CONSTRAINT uq_lkp_company_bk UNIQUE (codeset_name, company_cd)
);

CREATE INDEX IF NOT EXISTS idx_lkp_company_codeset_name ON reference.lkp_company (codeset_name);

-- Domains: claim, general, policy; codesets: gender_flag, marital_status_flag, primary_spouse_flag, tax_ssn_flag, cause_of_loss_flag, payment_cycle_date_flag, invoice_status_flag, payment_type_flag, recovery_probability_flag, base_rider_flag, group_policy_offering_flag, group_policy_program_type_flag
CREATE TABLE IF NOT EXISTS reference.lkp_flag (
    lookup_hk VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    codeset_name TEXT NOT NULL,
    flag_value TEXT NOT NULL,
    flag_label TEXT NOT NULL,
    CONSTRAINT pk_lkp_flag PRIMARY KEY (lookup_hk),
    CONSTRAINT uq_lkp_flag_bk UNIQUE (codeset_name, flag_value)
);

CREATE INDEX IF NOT EXISTS idx_lkp_flag_codeset_name ON reference.lkp_flag (codeset_name);

-- Domains: general; codesets: country, subdivision
CREATE TABLE IF NOT EXISTS reference.lkp_geography (
    lookup_hk VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    codeset_name TEXT NOT NULL,
    geography_cd TEXT NOT NULL,
    geography_name TEXT NOT NULL,
    geography_type TEXT,
    soverign_ind BOOLEAN,
    parent_key VARCHAR(64),
    CONSTRAINT pk_lkp_geography PRIMARY KEY (lookup_hk),
    CONSTRAINT uq_lkp_geography_bk UNIQUE (codeset_name, geography_cd)
);

CREATE INDEX IF NOT EXISTS idx_lkp_geography_codeset_name ON reference.lkp_geography (codeset_name);

-- Domains: claim; codesets: invoice_unpaid_reason
CREATE TABLE IF NOT EXISTS reference.lkp_invoice_unpaid_reason (
    lookup_hk VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    codeset_name TEXT NOT NULL,
    unpaid_invoice_reason_cd TEXT NOT NULL,
    unpaid_invoice_reason TEXT NOT NULL,
    CONSTRAINT pk_lkp_invoice_unpaid_reason PRIMARY KEY (lookup_hk),
    CONSTRAINT uq_lkp_invoice_unpaid_reason_bk UNIQUE (codeset_name, unpaid_invoice_reason_cd)
);

CREATE INDEX IF NOT EXISTS idx_lkp_invoice_unpaid_reason_codeset_name ON reference.lkp_invoice_unpaid_reason (codeset_name);

-- Domains: general; codesets: office
CREATE TABLE IF NOT EXISTS reference.lkp_office (
    lookup_hk VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    codeset_name TEXT NOT NULL,
    office_cd TEXT NOT NULL,
    office_name TEXT NOT NULL,
    country_key VARCHAR(64),
    state_key VARCHAR(64),
    CONSTRAINT pk_lkp_office PRIMARY KEY (lookup_hk),
    CONSTRAINT uq_lkp_office_bk UNIQUE (codeset_name, office_cd)
);

CREATE INDEX IF NOT EXISTS idx_lkp_office_codeset_name ON reference.lkp_office (codeset_name);

-- Domains: policy; codesets: partnership
CREATE TABLE IF NOT EXISTS reference.lkp_partnership (
    lookup_hk VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    codeset_name TEXT NOT NULL,
    partnership_cd TEXT NOT NULL,
    partnership_desc TEXT NOT NULL,
    CONSTRAINT pk_lkp_partnership PRIMARY KEY (lookup_hk),
    CONSTRAINT uq_lkp_partnership_bk UNIQUE (codeset_name, partnership_cd)
);

CREATE INDEX IF NOT EXISTS idx_lkp_partnership_codeset_name ON reference.lkp_partnership (codeset_name);

-- Domains: claim; codesets: payment_method
CREATE TABLE IF NOT EXISTS reference.lkp_payment_method (
    lookup_hk VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    codeset_name TEXT NOT NULL,
    payment_method_cd TEXT NOT NULL,
    payment_method_name TEXT NOT NULL,
    CONSTRAINT pk_lkp_payment_method PRIMARY KEY (lookup_hk),
    CONSTRAINT uq_lkp_payment_method_bk UNIQUE (codeset_name, payment_method_cd)
);

CREATE INDEX IF NOT EXISTS idx_lkp_payment_method_codeset_name ON reference.lkp_payment_method (codeset_name);

-- Domains: policy; codesets: policy_status
CREATE TABLE IF NOT EXISTS reference.lkp_policy_status (
    lookup_hk VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    codeset_name TEXT NOT NULL,
    policy_status_cd TEXT NOT NULL,
    policy_status TEXT NOT NULL,
    CONSTRAINT pk_lkp_policy_status PRIMARY KEY (lookup_hk),
    CONSTRAINT uq_lkp_policy_status_bk UNIQUE (codeset_name, policy_status_cd)
);

CREATE INDEX IF NOT EXISTS idx_lkp_policy_status_codeset_name ON reference.lkp_policy_status (codeset_name);

-- Domains: policy; codesets: policy_termination_reason
CREATE TABLE IF NOT EXISTS reference.lkp_policy_termination_reason (
    lookup_hk VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    codeset_name TEXT NOT NULL,
    termination_reason_cd TEXT NOT NULL,
    termination_reason TEXT NOT NULL,
    CONSTRAINT pk_lkp_policy_termination_reason PRIMARY KEY (lookup_hk),
    CONSTRAINT uq_lkp_policy_termination_reason_bk UNIQUE (codeset_name, termination_reason_cd)
);

CREATE INDEX IF NOT EXISTS idx_lkp_policy_termination_reason_codeset_name ON reference.lkp_policy_termination_reason (codeset_name);

-- Domains: policy; codesets: product_mapping
CREATE TABLE IF NOT EXISTS reference.lkp_product_mapping (
    lookup_hk VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    codeset_name TEXT NOT NULL,
    product_mapping_cd TEXT NOT NULL,
    product_mapping_name TEXT NOT NULL,
    CONSTRAINT pk_lkp_product_mapping PRIMARY KEY (lookup_hk),
    CONSTRAINT uq_lkp_product_mapping_bk UNIQUE (codeset_name, product_mapping_cd)
);

CREATE INDEX IF NOT EXISTS idx_lkp_product_mapping_codeset_name ON reference.lkp_product_mapping (codeset_name);

-- Domains: policy; codesets: product_type
CREATE TABLE IF NOT EXISTS reference.lkp_product_type (
    lookup_hk VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    codeset_name TEXT NOT NULL,
    product_type_cd TEXT NOT NULL,
    product_type_name TEXT NOT NULL,
    CONSTRAINT pk_lkp_product_type PRIMARY KEY (lookup_hk),
    CONSTRAINT uq_lkp_product_type_bk UNIQUE (codeset_name, product_type_cd)
);

CREATE INDEX IF NOT EXISTS idx_lkp_product_type_codeset_name ON reference.lkp_product_type (codeset_name);

-- Domains: claim; codesets: provider_category
CREATE TABLE IF NOT EXISTS reference.lkp_provider_category (
    lookup_hk VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    codeset_name TEXT NOT NULL,
    provider_category_cd TEXT NOT NULL,
    provider_category_name TEXT NOT NULL,
    CONSTRAINT pk_lkp_provider_category PRIMARY KEY (lookup_hk),
    CONSTRAINT uq_lkp_provider_category_bk UNIQUE (codeset_name, provider_category_cd)
);

CREATE INDEX IF NOT EXISTS idx_lkp_provider_category_codeset_name ON reference.lkp_provider_category (codeset_name);

-- Domains: claim; codesets: provider_type
CREATE TABLE IF NOT EXISTS reference.lkp_provider_type (
    lookup_hk VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    codeset_name TEXT NOT NULL,
    provider_type_cd TEXT NOT NULL,
    provider_type_name TEXT NOT NULL,
    CONSTRAINT pk_lkp_provider_type PRIMARY KEY (lookup_hk),
    CONSTRAINT uq_lkp_provider_type_bk UNIQUE (codeset_name, provider_type_cd)
);

CREATE INDEX IF NOT EXISTS idx_lkp_provider_type_codeset_name ON reference.lkp_provider_type (codeset_name);

-- Domains: general; codesets: relationship
CREATE TABLE IF NOT EXISTS reference.lkp_relationship (
    lookup_hk VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    codeset_name TEXT NOT NULL,
    relationship_cd TEXT NOT NULL,
    relationship_name TEXT NOT NULL,
    CONSTRAINT pk_lkp_relationship PRIMARY KEY (lookup_hk),
    CONSTRAINT uq_lkp_relationship_bk UNIQUE (codeset_name, relationship_cd)
);

CREATE INDEX IF NOT EXISTS idx_lkp_relationship_codeset_name ON reference.lkp_relationship (codeset_name);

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

-- Domains: policy; codesets: survivorship_status
CREATE TABLE IF NOT EXISTS reference.lkp_survivorship_status (
    lookup_hk VARCHAR(64) NOT NULL,
    modified_by_user_id VARCHAR(50) NOT NULL,
    published_by_user_id VARCHAR(50) NOT NULL,
    record_start_dttm TIMESTAMP WITH TIME ZONE NOT NULL,
    codeset_name TEXT NOT NULL,
    survivorship_status_cd TEXT NOT NULL,
    survivorship_status_name TEXT NOT NULL,
    CONSTRAINT pk_lkp_survivorship_status PRIMARY KEY (lookup_hk),
    CONSTRAINT uq_lkp_survivorship_status_bk UNIQUE (codeset_name, survivorship_status_cd)
);

CREATE INDEX IF NOT EXISTS idx_lkp_survivorship_status_codeset_name ON reference.lkp_survivorship_status (codeset_name);


-- HISTORIC LOOKUPS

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

CREATE TABLE IF NOT EXISTS reference.hist_lkp_agent_channel (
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
    agent_channel_cd TEXT NOT NULL,
    agent_channel_name TEXT NOT NULL,
    CONSTRAINT pk_hist_lkp_agent_channel PRIMARY KEY (historic_record_sk),
    CONSTRAINT uq_hist_lkp_agent_channel_version UNIQUE (lookup_hk, record_start_dttm),
    CONSTRAINT ck_hist_lkp_agent_channel_period CHECK (record_end_dttm > record_start_dttm)
);

CREATE INDEX IF NOT EXISTS idx_hist_lkp_agent_channel_lookup_period ON reference.hist_lkp_agent_channel (lookup_hk, record_start_dttm, record_end_dttm);
CREATE UNIQUE INDEX IF NOT EXISTS ux_hist_lkp_agent_channel_one_active ON reference.hist_lkp_agent_channel (lookup_hk) WHERE current_ind;

CREATE TABLE IF NOT EXISTS reference.hist_lkp_agent_level (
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
    agent_level_cd TEXT NOT NULL,
    agent_level_name TEXT NOT NULL,
    CONSTRAINT pk_hist_lkp_agent_level PRIMARY KEY (historic_record_sk),
    CONSTRAINT uq_hist_lkp_agent_level_version UNIQUE (lookup_hk, record_start_dttm),
    CONSTRAINT ck_hist_lkp_agent_level_period CHECK (record_end_dttm > record_start_dttm)
);

CREATE INDEX IF NOT EXISTS idx_hist_lkp_agent_level_lookup_period ON reference.hist_lkp_agent_level (lookup_hk, record_start_dttm, record_end_dttm);
CREATE UNIQUE INDEX IF NOT EXISTS ux_hist_lkp_agent_level_one_active ON reference.hist_lkp_agent_level (lookup_hk) WHERE current_ind;

CREATE TABLE IF NOT EXISTS reference.hist_lkp_agent_status (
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
    agent_status_cd TEXT NOT NULL,
    agent_status TEXT NOT NULL,
    CONSTRAINT pk_hist_lkp_agent_status PRIMARY KEY (historic_record_sk),
    CONSTRAINT uq_hist_lkp_agent_status_version UNIQUE (lookup_hk, record_start_dttm),
    CONSTRAINT ck_hist_lkp_agent_status_period CHECK (record_end_dttm > record_start_dttm)
);

CREATE INDEX IF NOT EXISTS idx_hist_lkp_agent_status_lookup_period ON reference.hist_lkp_agent_status (lookup_hk, record_start_dttm, record_end_dttm);
CREATE UNIQUE INDEX IF NOT EXISTS ux_hist_lkp_agent_status_one_active ON reference.hist_lkp_agent_status (lookup_hk) WHERE current_ind;

CREATE TABLE IF NOT EXISTS reference.hist_lkp_billing_frequency (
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
    billing_frequency_cd TEXT NOT NULL,
    billing_frequency_desc TEXT NOT NULL,
    CONSTRAINT pk_hist_lkp_billing_frequency PRIMARY KEY (historic_record_sk),
    CONSTRAINT uq_hist_lkp_billing_frequency_version UNIQUE (lookup_hk, record_start_dttm),
    CONSTRAINT ck_hist_lkp_billing_frequency_period CHECK (record_end_dttm > record_start_dttm)
);

CREATE INDEX IF NOT EXISTS idx_hist_lkp_billing_frequency_lookup_period ON reference.hist_lkp_billing_frequency (lookup_hk, record_start_dttm, record_end_dttm);
CREATE UNIQUE INDEX IF NOT EXISTS ux_hist_lkp_billing_frequency_one_active ON reference.hist_lkp_billing_frequency (lookup_hk) WHERE current_ind;

CREATE TABLE IF NOT EXISTS reference.hist_lkp_claim_segment (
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
    claim_segment_cd TEXT NOT NULL,
    claim_segment_name TEXT NOT NULL,
    CONSTRAINT pk_hist_lkp_claim_segment PRIMARY KEY (historic_record_sk),
    CONSTRAINT uq_hist_lkp_claim_segment_version UNIQUE (lookup_hk, record_start_dttm),
    CONSTRAINT ck_hist_lkp_claim_segment_period CHECK (record_end_dttm > record_start_dttm)
);

CREATE INDEX IF NOT EXISTS idx_hist_lkp_claim_segment_lookup_period ON reference.hist_lkp_claim_segment (lookup_hk, record_start_dttm, record_end_dttm);
CREATE UNIQUE INDEX IF NOT EXISTS ux_hist_lkp_claim_segment_one_active ON reference.hist_lkp_claim_segment (lookup_hk) WHERE current_ind;

CREATE TABLE IF NOT EXISTS reference.hist_lkp_claims_diary_event (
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
    diary_event_cd TEXT NOT NULL,
    diary_event_name TEXT NOT NULL,
    CONSTRAINT pk_hist_lkp_claims_diary_event PRIMARY KEY (historic_record_sk),
    CONSTRAINT uq_hist_lkp_claims_diary_event_version UNIQUE (lookup_hk, record_start_dttm),
    CONSTRAINT ck_hist_lkp_claims_diary_event_period CHECK (record_end_dttm > record_start_dttm)
);

CREATE INDEX IF NOT EXISTS idx_hist_lkp_claims_diary_event_lookup_period ON reference.hist_lkp_claims_diary_event (lookup_hk, record_start_dttm, record_end_dttm);
CREATE UNIQUE INDEX IF NOT EXISTS ux_hist_lkp_claims_diary_event_one_active ON reference.hist_lkp_claims_diary_event (lookup_hk) WHERE current_ind;

CREATE TABLE IF NOT EXISTS reference.hist_lkp_company (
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
    company_cd TEXT NOT NULL,
    company_name TEXT NOT NULL,
    company_common_name TEXT,
    parent_company_key VARCHAR(64),
    CONSTRAINT pk_hist_lkp_company PRIMARY KEY (historic_record_sk),
    CONSTRAINT uq_hist_lkp_company_version UNIQUE (lookup_hk, record_start_dttm),
    CONSTRAINT ck_hist_lkp_company_period CHECK (record_end_dttm > record_start_dttm)
);

CREATE INDEX IF NOT EXISTS idx_hist_lkp_company_lookup_period ON reference.hist_lkp_company (lookup_hk, record_start_dttm, record_end_dttm);
CREATE UNIQUE INDEX IF NOT EXISTS ux_hist_lkp_company_one_active ON reference.hist_lkp_company (lookup_hk) WHERE current_ind;

CREATE TABLE IF NOT EXISTS reference.hist_lkp_flag (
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
    flag_value TEXT NOT NULL,
    flag_label TEXT NOT NULL,
    CONSTRAINT pk_hist_lkp_flag PRIMARY KEY (historic_record_sk),
    CONSTRAINT uq_hist_lkp_flag_version UNIQUE (lookup_hk, record_start_dttm),
    CONSTRAINT ck_hist_lkp_flag_period CHECK (record_end_dttm > record_start_dttm)
);

CREATE INDEX IF NOT EXISTS idx_hist_lkp_flag_lookup_period ON reference.hist_lkp_flag (lookup_hk, record_start_dttm, record_end_dttm);
CREATE UNIQUE INDEX IF NOT EXISTS ux_hist_lkp_flag_one_active ON reference.hist_lkp_flag (lookup_hk) WHERE current_ind;

CREATE TABLE IF NOT EXISTS reference.hist_lkp_geography (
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
    geography_cd TEXT NOT NULL,
    geography_name TEXT NOT NULL,
    geography_type TEXT,
    soverign_ind BOOLEAN,
    parent_key VARCHAR(64),
    CONSTRAINT pk_hist_lkp_geography PRIMARY KEY (historic_record_sk),
    CONSTRAINT uq_hist_lkp_geography_version UNIQUE (lookup_hk, record_start_dttm),
    CONSTRAINT ck_hist_lkp_geography_period CHECK (record_end_dttm > record_start_dttm)
);

CREATE INDEX IF NOT EXISTS idx_hist_lkp_geography_lookup_period ON reference.hist_lkp_geography (lookup_hk, record_start_dttm, record_end_dttm);
CREATE UNIQUE INDEX IF NOT EXISTS ux_hist_lkp_geography_one_active ON reference.hist_lkp_geography (lookup_hk) WHERE current_ind;

CREATE TABLE IF NOT EXISTS reference.hist_lkp_invoice_unpaid_reason (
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
    unpaid_invoice_reason_cd TEXT NOT NULL,
    unpaid_invoice_reason TEXT NOT NULL,
    CONSTRAINT pk_hist_lkp_invoice_unpaid_reason PRIMARY KEY (historic_record_sk),
    CONSTRAINT uq_hist_lkp_invoice_unpaid_reason_version UNIQUE (lookup_hk, record_start_dttm),
    CONSTRAINT ck_hist_lkp_invoice_unpaid_reason_period CHECK (record_end_dttm > record_start_dttm)
);

CREATE INDEX IF NOT EXISTS idx_hist_lkp_invoice_unpaid_reason_lookup_period ON reference.hist_lkp_invoice_unpaid_reason (lookup_hk, record_start_dttm, record_end_dttm);
CREATE UNIQUE INDEX IF NOT EXISTS ux_hist_lkp_invoice_unpaid_reason_one_active ON reference.hist_lkp_invoice_unpaid_reason (lookup_hk) WHERE current_ind;

CREATE TABLE IF NOT EXISTS reference.hist_lkp_office (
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
    office_cd TEXT NOT NULL,
    office_name TEXT NOT NULL,
    country_key VARCHAR(64),
    state_key VARCHAR(64),
    CONSTRAINT pk_hist_lkp_office PRIMARY KEY (historic_record_sk),
    CONSTRAINT uq_hist_lkp_office_version UNIQUE (lookup_hk, record_start_dttm),
    CONSTRAINT ck_hist_lkp_office_period CHECK (record_end_dttm > record_start_dttm)
);

CREATE INDEX IF NOT EXISTS idx_hist_lkp_office_lookup_period ON reference.hist_lkp_office (lookup_hk, record_start_dttm, record_end_dttm);
CREATE UNIQUE INDEX IF NOT EXISTS ux_hist_lkp_office_one_active ON reference.hist_lkp_office (lookup_hk) WHERE current_ind;

CREATE TABLE IF NOT EXISTS reference.hist_lkp_partnership (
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
    partnership_cd TEXT NOT NULL,
    partnership_desc TEXT NOT NULL,
    CONSTRAINT pk_hist_lkp_partnership PRIMARY KEY (historic_record_sk),
    CONSTRAINT uq_hist_lkp_partnership_version UNIQUE (lookup_hk, record_start_dttm),
    CONSTRAINT ck_hist_lkp_partnership_period CHECK (record_end_dttm > record_start_dttm)
);

CREATE INDEX IF NOT EXISTS idx_hist_lkp_partnership_lookup_period ON reference.hist_lkp_partnership (lookup_hk, record_start_dttm, record_end_dttm);
CREATE UNIQUE INDEX IF NOT EXISTS ux_hist_lkp_partnership_one_active ON reference.hist_lkp_partnership (lookup_hk) WHERE current_ind;

CREATE TABLE IF NOT EXISTS reference.hist_lkp_payment_method (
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
    payment_method_cd TEXT NOT NULL,
    payment_method_name TEXT NOT NULL,
    CONSTRAINT pk_hist_lkp_payment_method PRIMARY KEY (historic_record_sk),
    CONSTRAINT uq_hist_lkp_payment_method_version UNIQUE (lookup_hk, record_start_dttm),
    CONSTRAINT ck_hist_lkp_payment_method_period CHECK (record_end_dttm > record_start_dttm)
);

CREATE INDEX IF NOT EXISTS idx_hist_lkp_payment_method_lookup_period ON reference.hist_lkp_payment_method (lookup_hk, record_start_dttm, record_end_dttm);
CREATE UNIQUE INDEX IF NOT EXISTS ux_hist_lkp_payment_method_one_active ON reference.hist_lkp_payment_method (lookup_hk) WHERE current_ind;

CREATE TABLE IF NOT EXISTS reference.hist_lkp_policy_status (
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
    policy_status_cd TEXT NOT NULL,
    policy_status TEXT NOT NULL,
    CONSTRAINT pk_hist_lkp_policy_status PRIMARY KEY (historic_record_sk),
    CONSTRAINT uq_hist_lkp_policy_status_version UNIQUE (lookup_hk, record_start_dttm),
    CONSTRAINT ck_hist_lkp_policy_status_period CHECK (record_end_dttm > record_start_dttm)
);

CREATE INDEX IF NOT EXISTS idx_hist_lkp_policy_status_lookup_period ON reference.hist_lkp_policy_status (lookup_hk, record_start_dttm, record_end_dttm);
CREATE UNIQUE INDEX IF NOT EXISTS ux_hist_lkp_policy_status_one_active ON reference.hist_lkp_policy_status (lookup_hk) WHERE current_ind;

CREATE TABLE IF NOT EXISTS reference.hist_lkp_policy_termination_reason (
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
    termination_reason_cd TEXT NOT NULL,
    termination_reason TEXT NOT NULL,
    CONSTRAINT pk_hist_lkp_policy_termination_reason PRIMARY KEY (historic_record_sk),
    CONSTRAINT uq_hist_lkp_policy_termination_reason_version UNIQUE (lookup_hk, record_start_dttm),
    CONSTRAINT ck_hist_lkp_policy_termination_reason_period CHECK (record_end_dttm > record_start_dttm)
);

CREATE INDEX IF NOT EXISTS idx_hist_lkp_policy_termination_reason_lookup_period ON reference.hist_lkp_policy_termination_reason (lookup_hk, record_start_dttm, record_end_dttm);
CREATE UNIQUE INDEX IF NOT EXISTS ux_hist_lkp_policy_termination_reason_one_active ON reference.hist_lkp_policy_termination_reason (lookup_hk) WHERE current_ind;

CREATE TABLE IF NOT EXISTS reference.hist_lkp_product_mapping (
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
    product_mapping_cd TEXT NOT NULL,
    product_mapping_name TEXT NOT NULL,
    CONSTRAINT pk_hist_lkp_product_mapping PRIMARY KEY (historic_record_sk),
    CONSTRAINT uq_hist_lkp_product_mapping_version UNIQUE (lookup_hk, record_start_dttm),
    CONSTRAINT ck_hist_lkp_product_mapping_period CHECK (record_end_dttm > record_start_dttm)
);

CREATE INDEX IF NOT EXISTS idx_hist_lkp_product_mapping_lookup_period ON reference.hist_lkp_product_mapping (lookup_hk, record_start_dttm, record_end_dttm);
CREATE UNIQUE INDEX IF NOT EXISTS ux_hist_lkp_product_mapping_one_active ON reference.hist_lkp_product_mapping (lookup_hk) WHERE current_ind;

CREATE TABLE IF NOT EXISTS reference.hist_lkp_product_type (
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
    product_type_cd TEXT NOT NULL,
    product_type_name TEXT NOT NULL,
    CONSTRAINT pk_hist_lkp_product_type PRIMARY KEY (historic_record_sk),
    CONSTRAINT uq_hist_lkp_product_type_version UNIQUE (lookup_hk, record_start_dttm),
    CONSTRAINT ck_hist_lkp_product_type_period CHECK (record_end_dttm > record_start_dttm)
);

CREATE INDEX IF NOT EXISTS idx_hist_lkp_product_type_lookup_period ON reference.hist_lkp_product_type (lookup_hk, record_start_dttm, record_end_dttm);
CREATE UNIQUE INDEX IF NOT EXISTS ux_hist_lkp_product_type_one_active ON reference.hist_lkp_product_type (lookup_hk) WHERE current_ind;

CREATE TABLE IF NOT EXISTS reference.hist_lkp_provider_category (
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
    provider_category_cd TEXT NOT NULL,
    provider_category_name TEXT NOT NULL,
    CONSTRAINT pk_hist_lkp_provider_category PRIMARY KEY (historic_record_sk),
    CONSTRAINT uq_hist_lkp_provider_category_version UNIQUE (lookup_hk, record_start_dttm),
    CONSTRAINT ck_hist_lkp_provider_category_period CHECK (record_end_dttm > record_start_dttm)
);

CREATE INDEX IF NOT EXISTS idx_hist_lkp_provider_category_lookup_period ON reference.hist_lkp_provider_category (lookup_hk, record_start_dttm, record_end_dttm);
CREATE UNIQUE INDEX IF NOT EXISTS ux_hist_lkp_provider_category_one_active ON reference.hist_lkp_provider_category (lookup_hk) WHERE current_ind;

CREATE TABLE IF NOT EXISTS reference.hist_lkp_provider_type (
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
    provider_type_cd TEXT NOT NULL,
    provider_type_name TEXT NOT NULL,
    CONSTRAINT pk_hist_lkp_provider_type PRIMARY KEY (historic_record_sk),
    CONSTRAINT uq_hist_lkp_provider_type_version UNIQUE (lookup_hk, record_start_dttm),
    CONSTRAINT ck_hist_lkp_provider_type_period CHECK (record_end_dttm > record_start_dttm)
);

CREATE INDEX IF NOT EXISTS idx_hist_lkp_provider_type_lookup_period ON reference.hist_lkp_provider_type (lookup_hk, record_start_dttm, record_end_dttm);
CREATE UNIQUE INDEX IF NOT EXISTS ux_hist_lkp_provider_type_one_active ON reference.hist_lkp_provider_type (lookup_hk) WHERE current_ind;

CREATE TABLE IF NOT EXISTS reference.hist_lkp_relationship (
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
    relationship_cd TEXT NOT NULL,
    relationship_name TEXT NOT NULL,
    CONSTRAINT pk_hist_lkp_relationship PRIMARY KEY (historic_record_sk),
    CONSTRAINT uq_hist_lkp_relationship_version UNIQUE (lookup_hk, record_start_dttm),
    CONSTRAINT ck_hist_lkp_relationship_period CHECK (record_end_dttm > record_start_dttm)
);

CREATE INDEX IF NOT EXISTS idx_hist_lkp_relationship_lookup_period ON reference.hist_lkp_relationship (lookup_hk, record_start_dttm, record_end_dttm);
CREATE UNIQUE INDEX IF NOT EXISTS ux_hist_lkp_relationship_one_active ON reference.hist_lkp_relationship (lookup_hk) WHERE current_ind;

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

CREATE TABLE IF NOT EXISTS reference.hist_lkp_survivorship_status (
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
    survivorship_status_cd TEXT NOT NULL,
    survivorship_status_name TEXT NOT NULL,
    CONSTRAINT pk_hist_lkp_survivorship_status PRIMARY KEY (historic_record_sk),
    CONSTRAINT uq_hist_lkp_survivorship_status_version UNIQUE (lookup_hk, record_start_dttm),
    CONSTRAINT ck_hist_lkp_survivorship_status_period CHECK (record_end_dttm > record_start_dttm)
);

CREATE INDEX IF NOT EXISTS idx_hist_lkp_survivorship_status_lookup_period ON reference.hist_lkp_survivorship_status (lookup_hk, record_start_dttm, record_end_dttm);
CREATE UNIQUE INDEX IF NOT EXISTS ux_hist_lkp_survivorship_status_one_active ON reference.hist_lkp_survivorship_status (lookup_hk) WHERE current_ind;


-- EXPLICIT CURRENT-STATE RELATIONSHIPS

ALTER TABLE reference.lkp_company
    ADD CONSTRAINT fk_lkp_company_parent_company_key
    FOREIGN KEY (parent_company_key) REFERENCES reference.lkp_company (lookup_hk)
    DEFERRABLE INITIALLY IMMEDIATE;

ALTER TABLE reference.lkp_geography
    ADD CONSTRAINT fk_lkp_geography_parent_key
    FOREIGN KEY (parent_key) REFERENCES reference.lkp_geography (lookup_hk)
    DEFERRABLE INITIALLY IMMEDIATE;

ALTER TABLE reference.lkp_office
    ADD CONSTRAINT fk_lkp_office_country_key
    FOREIGN KEY (country_key) REFERENCES reference.lkp_geography (lookup_hk)
    DEFERRABLE INITIALLY IMMEDIATE;

ALTER TABLE reference.lkp_office
    ADD CONSTRAINT fk_lkp_office_state_key
    FOREIGN KEY (state_key) REFERENCES reference.lkp_geography (lookup_hk)
    DEFERRABLE INITIALLY IMMEDIATE;
