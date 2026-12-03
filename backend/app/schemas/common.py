"""
Shapes shared by many endpoints.
"""

import math
from typing import Generic, TypeVar

from pydantic import BaseModel

# T is a placeholder for "any item type", e.g. Page[ServiceResponse], Page[BookingResponse]
T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    """One page of a list, the same shape for every list endpoint."""

    items: list[T]
    total: int  # total matching items in the database (all pages)
    page: int  # current page number, starting at 1
    size: int  # items per page
    pages: int  # total number of pages

    @classmethod
    def create(cls, items: list, total: int, page: int, size: int) -> "Page":
        return cls(
            items=items,
            total=total,
            page=page,
            size=size,
            pages=math.ceil(total / size) if total else 0,
        )
