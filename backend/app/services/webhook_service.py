import hashlib
import hmac
import json
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.models.webhook import WebhookDelivery, WebhookEndpoint


def sign_payload(secret: str, payload_bytes: bytes) -> str:
    return hmac.new(secret.encode("utf-8"), payload_bytes, hashlib.sha256).hexdigest()


def deliver_webhook(
    db: Session,
    endpoint: WebhookEndpoint,
    event_type: str,
    payload: dict[str, Any],
    dry_run: bool = False,
) -> WebhookDelivery:
    """Sign and dispatch an outbound webhook (or record dry-run delivery)."""
    body_bytes = json.dumps({"event": event_type, "data": payload}, sort_keys=True).encode("utf-8")
    signature = sign_payload(endpoint.secret, body_bytes)

    if dry_run:
        delivery = WebhookDelivery(
            webhook_id=endpoint.id,
            event_type=event_type,
            payload={"event": event_type, "data": payload, "signature": signature},
            status_code=200,
            response_body="dry-run-ok",
        )
        db.add(delivery)
        db.commit()
        db.refresh(delivery)
        return delivery

    status_code = 0
    resp_text = ""
    try:
        with httpx.Client(timeout=5) as client:
            r = client.post(
                endpoint.url,
                content=body_bytes,
                headers={"Content-Type": "application/json", "X-QuestArena-Signature": signature},
            )
            status_code = r.status_code
            resp_text = r.text[:500]
    except httpx.HTTPError as exc:
        status_code = 502
        resp_text = str(exc)[:500]

    delivery = WebhookDelivery(
        webhook_id=endpoint.id,
        event_type=event_type,
        payload={"event": event_type, "data": payload},
        status_code=status_code,
        response_body=resp_text,
    )
    db.add(delivery)
    db.commit()
    db.refresh(delivery)
    return delivery
