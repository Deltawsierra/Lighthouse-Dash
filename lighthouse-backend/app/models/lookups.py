"""Define models used for defining lookup table entries (i.e. a record in a lookup table)"""

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class LookupBase(BaseModel):
    model_config = ConfigDict(extra="allow")


class LookupDetail(LookupBase):
    lookup_hk: str = Field(pattern="^[0-9a-f]{64}$")
    modified_by_user_id: str | None = None
    published_by_user_id: str | None = None
    record_start_dttm: datetime
    codeset_name: str
