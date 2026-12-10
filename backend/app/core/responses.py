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


class SortParams:
    """Reusable FastAPI dependency for validated column sorting."""

    def __init__(
        self,
        sort_by: str = Query(default="created_at", description="Field name to sort by"),
        sort_dir: str = Query(default="desc", pattern="^(asc|desc)$", description="Sort direction"),
    ) -> None:
        self.sort_by = sort_by
        self.sort_dir = sort_dir


def apply_sorting(
    query: SAQuery,
    model: type,
    params: SortParams,
    allowed_fields: set[str],
    default_field: str = "id",
) -> SAQuery:
    """Apply safe allow-listed ordering to a SQLAlchemy query."""
    field_name = params.sort_by if params.sort_by in allowed_fields else default_field
    column = getattr(model, field_name, None)
    if column is None:
        return query
    return query.order_by(column.asc() if params.sort_dir == "asc" else column.desc())


def paginate_list[T](items: list[T], params: PaginationParams) -> tuple[list[T], PaginationMeta]:
    """Paginate an already-materialized list with consistent metadata."""
    total = len(items)
    sliced = items[params.offset : params.offset + params.page_size]
    total_pages = max(1, (total + params.page_size - 1) // params.page_size) if total else 0
    meta = PaginationMeta(
        page=params.page,
        page_size=params.page_size,
        total=total,
        total_pages=total_pages,
        has_next=params.page < total_pages,
        has_prev=params.page > 1 and total > 0,
    )
    return sliced, meta
