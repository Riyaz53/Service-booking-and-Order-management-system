"""
Request and response shapes for services.
"""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class ServiceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=2000)
    # ge=0: price can't be negative. 10 digits with 2 after the point, same as the database.
    price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    # gt=0: must be positive. le=480: max 8 hours, one working day.
    duration_minutes: int = Field(gt=0, le=480)
    is_active: bool = True

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Name must have at least 2 characters")
        return value


class ServiceUpdate(BaseModel):
    """
    For PATCH: every field is optional, the admin sends only what changes.
    e.g. {"price": 650} changes only the price.
    """

    name: str | None = Field(default=None, min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=2000)
    price: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    duration_minutes: int | None = Field(default=None, gt=0, le=480)
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()
            if len(value) < 2:
                raise ValueError("Name must have at least 2 characters")
        return value

    @model_validator(mode="after")
    def no_nulls_for_required_fields(self):
        # Leaving a field out is fine, but sending {"price": null} is not,
        # because these columns can't be empty in the database.
        # (description can be null, so it's not in this list)
        for field in ("name", "price", "duration_minutes", "is_active"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class ServiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    price: Decimal
    duration_minutes: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
