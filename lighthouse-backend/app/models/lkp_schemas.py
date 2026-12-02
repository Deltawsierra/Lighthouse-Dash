from pydantic import BaseModel

from .lkp_tables import LkpTableSummary


class LkpSchemaDetail(BaseModel):
    name: str
    description: str | None
    lookup_tables: list[LkpTableSummary]
