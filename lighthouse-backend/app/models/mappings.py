"""Define models used for defining mapping table entries (i.e. a record in the source reference map table)"""

from datetime import datetime
from pydantic import BaseModel, Field


class MappingDetail(BaseModel):
    source_reference_hk: str = Field(pattern="^[0-9a-f]{64}$")
    modified_by_user_id: str | None = None
    published_by_user_id: str | None = None
    record_start_dttm: datetime
    record_end_dttm: datetime
    current_ind: bool
    deleted_ind: bool
    codeset_name: str
    record_source_name: str
    source_reference_cd: str
    source_reference_name: str | None
    standard_lookup_hk: str | None = Field(default=None, pattern="^[0-9a-f]{64}$")
    mapping_notes: str | None
