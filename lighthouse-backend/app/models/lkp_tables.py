"""Define models used for defining lookup table definitions (i.e. the lookup table structure)"""

from pydantic import BaseModel

from .columns import ColDetail, ColRelationship
from .codesets import CodesetDetail


class LkpTableSummary(BaseModel):
    schema_name: str
    table_name: str
    description: str | None


class LkpTableDetail(BaseModel):
    schema_name: str
    table_name: str
    description: str | None
    row_count: int
    key_column: str
    primary_code: str
    primary_decode: str
    columns: list[ColDetail]
    codesets: list[CodesetDetail]
    relationships: list[ColRelationship]
