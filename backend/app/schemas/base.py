from typing import Any, Generic, List, Optional, TypeVar
from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class BaseSchema(BaseModel):
    """Base Pydantic schema with default configurations."""

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        arbitrary_types_allowed=True,
    )


class ResponseEnvelope(BaseSchema, Generic[T]):
    """Standard API envelope for responses."""

    success: bool = True
    data: Optional[T] = None
    message: Optional[str] = None


class PaginatedResponse(BaseSchema, Generic[T]):
    """Standard pagination envelope."""

    items: List[T]
    total: int
    page: int
    page_size: int
    total_pages: int
