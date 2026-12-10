from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, get_optional_user
from app.models.snippet import CodeSnippet
from app.models.user import User

router = APIRouter(prefix="/snippets", tags=["Code Playground"])

STARTER_TEMPLATES = [
    {
        "id": "py-two-sum",
        "title": "Two Sum (Hash Map)",
        "language": "python",
        "complexity": "O(n) time / O(n) space",
        "stdin": "2 7 11 15\n9",
        "code": "nums = list(map(int, input().split()))\ntarget = int(input())\nseen = {}\nfor i, n in enumerate(nums):\n    if target - n in seen:\n        print(seen[target - n], i)\n        break\n    seen[n] = i\n",
    },
    {
        "id": "js-bfs",
        "title": "Breadth-First Search Template",
        "language": "javascript",
        "complexity": "O(V + E)",
        "stdin": "",
        "code": "function bfs(graph, start) {\n  const visited = new Set([start]);\n  const queue = [start];\n  const order = [];\n  while (queue.length > 0) {\n    const node = queue.shift();\n    order.push(node);\n    for (const nxt of graph[node] || []) {\n      if (!visited.has(nxt)) { visited.add(nxt); queue.push(nxt); }\n    }\n  }\n  return order;\n}\nconsole.log(bfs({ A: ['B', 'C'], B: ['D'], C: [], D: [] }, 'A'));\n",
    },
    {
        "id": "cpp-fast-io",
        "title": "C++ Competitive Fast I/O",
        "language": "cpp",
        "complexity": "O(1) setup",
        "stdin": "5\n1 2 3 4 5",
        "code": "#include <iostream>\nusing namespace std;\nint main() {\n    ios::sync_with_stdio(false);\n    cin.tie(nullptr);\n    int n, x; long long s = 0;\n    if (cin >> n) { while (n--) { cin >> x; s += x; } }\n    cout << s << '\\n';\n    return 0;\n}\n",
    },
    {
        "id": "ts-binary-search",
        "title": "TypeScript Binary Search",
        "language": "typescript",
        "complexity": "O(log n)",
        "stdin": "",
        "code": "function binarySearch(arr: number[], target: number): number {\n  let lo = 0, hi = arr.length - 1;\n  while (lo <= hi) {\n    const mid = (lo + hi) >> 1;\n    if (arr[mid] === target) return mid;\n    if (arr[mid] < target) lo = mid + 1;\n    else hi = mid - 1;\n  }\n  return -1;\n}\nconsole.log(binarySearch([1, 3, 5, 7, 9], 7));\n",
    },
]


class SnippetCreate(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    language: str = "python"
    code: str = Field(min_length=1, max_length=20000)
    is_public: bool = True


class SnippetUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=160)
    code: str | None = Field(default=None, min_length=1, max_length=20000)
    is_public: bool | None = None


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


@router.get("/templates")
def list_starter_templates(language: str | None = Query(default=None)):
    if language:
        return [t for t in STARTER_TEMPLATES if t["language"].lower() == language.strip().lower()]
    return STARTER_TEMPLATES


@router.get("/popular", response_model=list[SnippetOut])
def list_popular_snippets(
    language: str | None = Query(default=None),
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    stmt = select(CodeSnippet).where(CodeSnippet.is_public.is_(True))
    if language:
        stmt = stmt.where(CodeSnippet.language == language.strip().lower())
    return list(
        db.scalars(stmt.order_by(CodeSnippet.forks_count.desc(), CodeSnippet.id.desc()).limit(limit)).all()
    )


@router.get("/stats")
def get_snippet_stats(db: Session = Depends(get_db)):
    total_public = int(
        db.scalar(select(func.count(CodeSnippet.id)).where(CodeSnippet.is_public.is_(True))) or 0
    )
    total_forks = int(
        db.scalar(select(func.coalesce(func.sum(CodeSnippet.forks_count), 0)).where(CodeSnippet.is_public.is_(True)))
        or 0
    )
    lang_rows = db.execute(
        select(CodeSnippet.language, func.count(CodeSnippet.id))
        .where(CodeSnippet.is_public.is_(True))
        .group_by(CodeSnippet.language)
    ).all()
    return {
        "total_public_snippets": total_public,
        "total_forks": total_forks,
        "by_language": {lang: int(cnt) for lang, cnt in lang_rows},
    }


@router.get("/my", response_model=list[SnippetOut])
def list_my_snippets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = (
        select(CodeSnippet)
        .where(CodeSnippet.user_id == current_user.id)
        .order_by(CodeSnippet.created_at.desc())
        .limit(50)
    )
    return list(db.scalars(stmt).all())


@router.get("", response_model=list[SnippetOut])
def list_snippets(
    language: str | None = Query(default=None),
    q: str | None = Query(default=None),
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    if current_user:
        stmt = select(CodeSnippet).where(
            or_(CodeSnippet.is_public.is_(True), CodeSnippet.user_id == current_user.id)
        )
    else:
        stmt = select(CodeSnippet).where(CodeSnippet.is_public.is_(True))
    if language:
        stmt = stmt.where(CodeSnippet.language == language.strip().lower())
    if q:
        stmt = stmt.where(CodeSnippet.title.ilike(f"%{q.strip()}%"))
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


@router.patch("/{snippet_id}", response_model=SnippetOut)
def update_snippet(
    snippet_id: int,
    payload: SnippetUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    snip = db.get(CodeSnippet, snippet_id)
    if not snip:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Snippet not found")
    if snip.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not snippet owner")
    if payload.title is not None:
        snip.title = payload.title
    if payload.code is not None:
        snip.code = payload.code
    if payload.is_public is not None:
        snip.is_public = payload.is_public
    db.add(snip)
    db.commit()
    db.refresh(snip)
    return snip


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
