from typing import Any

from sqlalchemy.orm import Query as SAQuery
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.responses import PaginationMeta, PaginationParams, SortParams, apply_sorting, paginate_query


class BaseRepository[ModelT]:
    """Generic SQLAlchemy repository providing standardized CRUD, lookup, and pagination."""

    def __init__(self, db: Session, model: type[ModelT], resource_name: str | None = None) -> None:
        self.db = db
        self.model = model
        self.resource_name = resource_name or model.__name__

    def query(self) -> SAQuery:
        return self.db.query(self.model)

    def get_by_id(self, entity_id: int) -> ModelT | None:
        return self.db.get(self.model, entity_id)

    def get_or_404(self, entity_id: int) -> ModelT:
        entity = self.get_by_id(entity_id)
        if entity is None:
            raise NotFoundError(f"{self.resource_name} #{entity_id} not found")
        return entity

    def exists(self, entity_id: int) -> bool:
        return self.get_by_id(entity_id) is not None

    def count(self) -> int:
        return self.query().count()

    def create(self, entity: ModelT, *, commit: bool = True, refresh: bool = True) -> ModelT:
        self.db.add(entity)
        if commit:
            self.db.commit()
            if refresh:
                self.db.refresh(entity)
        else:
            self.db.flush()
        return entity

    def update_fields(
        self,
        entity: ModelT,
        updates: dict[str, Any],
        *,
        commit: bool = True,
        refresh: bool = True,
    ) -> ModelT:
        for key, value in updates.items():
            if hasattr(entity, key):
                setattr(entity, key, value)
        if commit:
            self.db.commit()
            if refresh:
                self.db.refresh(entity)
        else:
            self.db.flush()
        return entity

    def delete(self, entity: ModelT, *, commit: bool = True) -> None:
        self.db.delete(entity)
        if commit:
            self.db.commit()
        else:
            self.db.flush()

    def list_paginated(
        self,
        params: PaginationParams,
        *,
        query: SAQuery | None = None,
        sort: SortParams | None = None,
        allowed_sort_fields: set[str] | None = None,
        default_sort_field: str = "id",
    ) -> tuple[list[ModelT], PaginationMeta]:
        q = query if query is not None else self.query()
        if sort is not None and allowed_sort_fields:
            q = apply_sorting(
                q,
                self.model,
                sort,
                allowed_fields=allowed_sort_fields,
                default_field=default_sort_field,
            )
        return paginate_query(q, params)
