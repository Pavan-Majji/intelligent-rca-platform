"""Schemas shared by several endpoints."""

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

from app.domain.constants import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE

T = TypeVar("T")


class ORMSchema(BaseModel):
    """Base for response schemas that are built from ORM objects."""

    model_config = ConfigDict(from_attributes=True)


class Page(BaseModel, Generic[T]):  # noqa: UP046
    """One page of a list endpoint."""

    items: list[T]
    total: int = Field(description="Total rows that match the filters")
    skip: int = Field(ge=0)
    limit: int = Field(ge=1, le=MAX_PAGE_SIZE, default=DEFAULT_PAGE_SIZE)


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Any = None
    request_id: str | None = None


class ErrorResponse(BaseModel):
    """Standard error body returned by every failing request."""

    error: ErrorDetail
