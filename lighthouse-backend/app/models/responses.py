from typing import Generic, TypeVar
from pydantic import BaseModel, computed_field

T = TypeVar("T")


class ListResponse(BaseModel, Generic[T]):
    data: list[T]

    @computed_field
    @property
    def count(self) -> int:
        return len(self.data)


class PageResponse(ListResponse[T], Generic[T]):
    total: int
    limit: int
    offset: int
