from typing import Any

from fastapi import Request
from sqlalchemy.orm import Session

from app.models.audit import AuditLog


def record_audit_event(
    db: Session,
    *,
    action: str,
    resource_type: str,
    resource_id: str | int = "",
    user_id: int | None = None,
    request: Request | None = None,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    """Persist an immutable audit log entry."""
    ip_addr = ""
    user_agent = ""
    if request is not None:
        ip_addr = request.client.host if request.client else ""
        user_agent = request.headers.get("user-agent", "")[:255]

    entry = AuditLog(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        ip_address=ip_addr,
        user_agent=user_agent,
        details=details or {},
    )
    db.add(entry)
    db.flush()
    return entry
