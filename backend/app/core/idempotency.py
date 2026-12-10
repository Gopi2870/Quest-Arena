import hashlib
import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.models.idempotency import IdempotencyRecord


def compute_request_hash(payload: Any) -> str:
    """Deterministic SHA-256 hash of a JSON-serializable request payload."""
    serialized = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def check_or_store_idempotency(
    db: Session,
    *,
    key: str,
    user_id: int,
    endpoint: str,
    payload: Any,
    status_code: int = 200,
    response_body: dict | None = None,
) -> tuple[bool, dict | None]:
    """
    Check if an idempotency key already exists for (user_id, endpoint).
    Returns (is_replay, cached_response). Raises ConflictError if payload hash differs.
    """
    req_hash = compute_request_hash(payload)
    existing = db.scalar(
        select(IdempotencyRecord).where(
            IdempotencyRecord.idempotency_key == key,
            IdempotencyRecord.user_id == user_id,
            IdempotencyRecord.endpoint == endpoint,
        )
    )
    if existing:
        if existing.request_hash != req_hash:
            raise ConflictError("Idempotency key reused with a different request payload")
        return True, existing.response_body

    record = IdempotencyRecord(
        idempotency_key=key,
        user_id=user_id,
        endpoint=endpoint,
        request_hash=req_hash,
        status_code=status_code,
        response_body=response_body or {},
    )
    db.add(record)
    db.commit()
    return False, None
