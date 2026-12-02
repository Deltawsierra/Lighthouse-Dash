from pydantic import BaseModel, model_validator


class CodesetDetail(BaseModel):
    name: str
    description: str | None
    has_lookup: bool
    lookup_schema: str | None
    lookup_table: str | None
    mapping_table: str

    @model_validator(mode="after")
    def check_lookup_status(self) -> "CodesetDetail":
        if self.has_lookup and (not self.lookup_schema or not self.lookup_table):
            raise ValueError(
                "lookup table reference missing when required."
            )
        return self
