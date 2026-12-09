from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, get_optional_user
from app.models.snippet import CodeSnippet
from app.models.user import User

router = APIRouter(prefix="/snippets", tags=["Code Playground"])


class SnippetCreate(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    language: str = "python"
    code: str = Field(min_length=1, max_length=20000)
    is_public: bool = True


class SnippetOut(BaseModel):
    id: int
    user_id: int
    title: str
    language: str
    code: str
    is_public: bool
    forks_count: int
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("", response_model=list[SnippetOut])
def list_snippets(
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    if current_user:
        stmt = select(CodeSnippet).where(
            or_(CodeSnippet.is_public.is_(True), CodeSnippet.user_id == current_user.id)
        )
    else:
        stmt = select(CodeSnippet).where(CodeSnippet.is_public.is_(True))
    return list(db.scalars(stmt.order_by(CodeSnippet.created_at.desc()).limit(50)).all())


@router.post("", response_model=SnippetOut, status_code=status.HTTP_201_CREATED)
def create_snippet(
    payload: SnippetCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    snip = CodeSnippet(
        user_id=current_user.id,
        title=payload.title,
        language=payload.language,
        code=payload.code,
        is_public=payload.is_public,
    )
    db.add(snip)
    db.commit()
    db.refresh(snip)
    return snip


@router.post("/{snippet_id}/fork", response_model=SnippetOut, status_code=status.HTTP_201_CREATED)
def fork_snippet(
    snippet_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    orig = db.get(CodeSnippet, snippet_id)
    if not orig or (not orig.is_public and orig.user_id != current_user.id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Snippet not found")

    orig.forks_count += 1
    forked = CodeSnippet(
        user_id=current_user.id,
        title=f"Fork of {orig.title}",
        language=orig.language,
        code=orig.code,
        is_public=True,
    )
    db.add(orig)
    db.add(forked)
    db.commit()
    db.refresh(forked)
    return forked


@router.delete("/{snippet_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_snippet(
    snippet_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    snip = db.get(CodeSnippet, snippet_id)
    if not snip:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Snippet not found")
    if snip.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")
    db.delete(snip)
    db.commit()
