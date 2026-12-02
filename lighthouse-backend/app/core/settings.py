from functools import lru_cache
from datetime import datetime, UTC

from dotenv import load_dotenv

from pydantic import Field
from pydantic_settings import BaseSettings

load_dotenv()


class Settings(BaseSettings):
    # Application details
    VERSION: str = "DEV"

    # Azure authentication
    AZURE_TENANT_ID: str = Field(min_length=36)
    AZURE_CLIENT_ID: str = Field(min_length=36)

    # Databricks connection
    DATABRICKS_HOST: str = Field(min_length=1)
    DATABRICKS_TOKEN: str | None = None
    DATABRICKS_CLIENT_ID: str | None = None
    DATABRICKS_CLIENT_SECRET: str | None = None

    # Lakebase connection
    DATABASE: str = Field(min_length=1)
    SCHEMA: str = Field(min_length=1)
    PGHOST: str | None = None
    PGPORT: str = "5432"
    PGUSER: str | None = None
    LAKEBASE_PROJECT_ID: str = Field(min_length=1)
    LAKEBASE_BRANCH_ID: str = Field(min_length=1)
    LAKEBASE_ENDPOINT_ID: str = Field(min_length=1)

    @property
    def LAKEBASE_ENDPOINT_NAME(self):
        return f"projects/{self.LAKEBASE_PROJECT_ID}/branches/{self.LAKEBASE_BRANCH_ID}/endpoints/{self.LAKEBASE_ENDPOINT_ID}"

    # Authorization
    SCOPE_WILDCARD: str = "*"

    # Common
    # NOTE: JSON/JSONB data types are not allowed in lookup tables.
    PG_DATATYPE_MAP: dict[str, str] = {
        "char": "string",
        "bpchar": "string",
        "varchar": "string",
        "text": "string",
        "date": "date",
        "time": "time",
        "timestamp": "datetime",
        "timestamptz": "datetime",
        "bool": "bool",
        "int2": "int",
        "int4": "int",
        "int8": "int",
        "float4": "float",
        "float8": "float",
        "numeric": "numeric",
        "uuid": "uuid",
    }

    # Mapping settings
    MAPPING_SCHEMA: str = "mapping"
    MAPPING_TABLE: str = "source_reference_map"

    # Default metadata values
    SYSTEM_USER: str = "__system__"
    MAX_TIMESTAMP: datetime = datetime.max.replace(tzinfo=UTC)
    DEFAULT_RECORD_CODE: str = "UNMAPPED"

    # Hashing
    # TODO: standardize these values with EDH
    HASH_NULL_SENTINEL: str = "\x1a"  # ascii substitute character; chr(26) in postgres
    HASH_FIELD_SEPARATOR: str = "\x1f"  # ascii unit separator character; chr(31) in postgres
    SPARK_XXHASH64_SEED: int = 42  # Hashing seed used by pyspark for xxhash64 algorithm

    # DEPRECATED

    # --- Reference-data model conventions ---------------------------------
    # Structural facts about the lkp_ / hist_lkp_ pattern, centralized here,
    # these define what the API will accept as a valid lookup table and how
    # each column is classified.
    #
    # These are deliberately NOT deployment config. KEY_COLUMN and the three
    # suffixes also determine which columns feed record_hash, so
    # overriding them per environment would make the Python hashes diverge
    # from ddl/load/load_hist_lkp_*.sql.
    LKP_PREFIX: str = "lkp_"
    HIST_PREFIX: str = "hist_"

    KEY_COLUMN: str = "lookup_hk"

    CODE_SUFFIX: str = "_cd"
    DECODE_SUFFIX: str = "_name"
    DESC_SUFFIX: str = "_desc"

    # Columns present on every lookup table that are bookkeeping rather than
    # business values. LkpTable.column_role() checks KEY_COLUMN before this
    # set, so "lookup_hk" here is never reached today; it is kept so the
    # classification stays correct if KEY_COLUMN is ever renamed.
    AUDIT_COLUMNS: frozenset[str] = frozenset(
        {
            "lookup_hk",
            "modified_by_user_id",
            "published_by_user_id",
            "record_start_dttm",
            "codeset_name",
        }
    )


@lru_cache
def get_settings() -> Settings:
    # Cached: constructed once per process, then reused
    return Settings()
