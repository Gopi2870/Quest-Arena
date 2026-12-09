from fastapi import Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Query as SAQuery


class PaginationParams:
    """Reusable FastAPI dependency for bounded limit/offset pagination."""

    def __init__(
        self,
        page: int = Query(default=1, ge=1, le=1000, description="1-based page number"),
        page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    ) -> None:
        self.page = page
        self.page_size = page_size

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


class PaginationMeta(BaseModel):
    page: int
    page_size: int
    total: int
    total_pages: int
    has_next: bool
    has_prev: bool


class PaginatedResponse[T](BaseModel):
    items: list[T]
    meta: PaginationMeta


class MessageResponse(BaseModel):
    message: str
    ok: bool = Field(default=True)


def paginate_query(query: SAQuery, params: PaginationParams) -> tuple[list, PaginationMeta]:
    """Execute a SQLAlchemy query with pagination and return items + metadata."""
    total = query.count()
    items = query.offset(params.offset).limit(params.page_size).all()
    total_pages = max(1, (total + params.page_size - 1) // params.page_size) if total else 0
    meta = PaginationMeta(
        page=params.page,
        page_size=params.page_size,
        total=total,
        total_pages=total_pages,
        has_next=params.page < total_pages,
        has_prev=params.page > 1 and total > 0,
    )
    return items, meta
