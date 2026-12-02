from enum import Enum
from pydantic import BaseModel


class ColRoleEnum(str, Enum):
    KEY = "KEY"
    METADATA = "METADATA"
    BUSINESS = "BUSINESS"


class ColDetail(BaseModel):
    name: str
    role: ColRoleEnum
    datatype: str
    nullable: bool
    editable: bool


class DisplayCol(BaseModel):
    name: str
    label: str | None = None


class ColRelationship(BaseModel):
    source_schema: str | None = None  # Optional because values are often implied
    source_table: str | None = None  # Optional because values are often implied
    source_column: str
    target_schema: str
    target_table: str
    target_codesets: list[str]
    display_columns: list[DisplayCol]
