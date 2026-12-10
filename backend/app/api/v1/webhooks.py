import secrets
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.webhook import WebhookDelivery, WebhookEndpoint
from app.services.webhook_service import deliver_webhook

router = APIRouter(prefix="/webhooks", tags=["Developer Webhooks"])


class WebhookCreate(BaseModel):
    url: str = Field(min_length=8, max_length=500)
    events: list[str] = Field(default_factory=lambda: ["submission.graded", "xp.awarded"])


class WebhookOut(BaseModel):
    id: int
    url: str
    events: list[str]
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class WebhookCreatedOut(WebhookOut):
    secret: str


class DeliveryOut(BaseModel):
    id: int
    event_type: str
    status_code: int
    response_body: str
    delivered_at: datetime

    model_config = {"from_attributes": True}


@router.get("", response_model=list[WebhookOut])
def list_webhooks(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = (
        select(WebhookEndpoint)
        .where(WebhookEndpoint.user_id == current_user.id)
        .order_by(WebhookEndpoint.created_at.desc())
    )
    return list(db.scalars(stmt).all())


@router.get("/summary")
def get_webhooks_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    endpoints = list(db.scalars(select(WebhookEndpoint).where(WebhookEndpoint.user_id == current_user.id)).all())
    ep_ids = [ep.id for ep in endpoints]
    if not ep_ids:
        return {
            "total_endpoints": 0,
            "active_endpoints": 0,
            "total_deliveries": 0,
            "successful_deliveries": 0,
            "failed_deliveries": 0,
            "success_rate": 0.0,
        }
    total_deliveries = int(
        db.scalar(select(func.count(WebhookDelivery.id)).where(WebhookDelivery.webhook_id.in_(ep_ids))) or 0
    )
    successful = int(
        db.scalar(
            select(func.count(WebhookDelivery.id)).where(
                WebhookDelivery.webhook_id.in_(ep_ids),
                WebhookDelivery.status_code >= 200,
                WebhookDelivery.status_code < 300,
            )
        )
        or 0
    )
    failed = total_deliveries - successful
    success_rate = round((successful / total_deliveries) * 100.0, 2) if total_deliveries > 0 else 0.0
    return {
        "total_endpoints": len(endpoints),
        "active_endpoints": sum(1 for ep in endpoints if ep.is_active),
        "total_deliveries": total_deliveries,
        "successful_deliveries": successful,
        "failed_deliveries": failed,
        "success_rate": success_rate,
    }


@router.post("", response_model=WebhookCreatedOut, status_code=status.HTTP_201_CREATED)
def create_webhook(
    payload: WebhookCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    secret = f"whsec_{secrets.token_hex(16)}"
    normalized_url = payload.url.strip()
    if not normalized_url.startswith(("https://", "http://")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Webhook URL must use http:// or https://",
        )
    ep = WebhookEndpoint(
        user_id=current_user.id,
        url=normalized_url,
        secret=secret,
        events=payload.events,
    )
    db.add(ep)
    db.commit()
    db.refresh(ep)
    return WebhookCreatedOut(**WebhookOut.model_validate(ep).model_dump(), secret=secret)


@router.post("/{webhook_id}/test", response_model=DeliveryOut)
def test_webhook_delivery(
    webhook_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ep = db.get(WebhookEndpoint, webhook_id)
    if not ep or ep.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Webhook not found")
    return deliver_webhook(
        db,
        ep,
        event_type="webhook.ping",
        payload={"message": "QuestArena webhook test"},
        dry_run=True,
    )


@router.get("/{webhook_id}/deliveries", response_model=list[DeliveryOut])
def list_webhook_deliveries(
    webhook_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ep = db.get(WebhookEndpoint, webhook_id)
    if not ep or ep.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Webhook not found")
    stmt = (
        select(WebhookDelivery)
        .where(WebhookDelivery.webhook_id == webhook_id)
        .order_by(WebhookDelivery.delivered_at.desc())
        .limit(25)
    )
    return list(db.scalars(stmt).all())


@router.post("/{webhook_id}/rotate-secret", response_model=WebhookCreatedOut)
def rotate_webhook_secret(
    webhook_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ep = db.get(WebhookEndpoint, webhook_id)
    if not ep or ep.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Webhook not found")
    ep.secret = f"whsec_{secrets.token_hex(16)}"
    db.add(ep)
    db.commit()
    db.refresh(ep)
    return WebhookCreatedOut(**WebhookOut.model_validate(ep).model_dump(), secret=ep.secret)


@router.post("/{webhook_id}/toggle", response_model=WebhookOut)
def toggle_webhook_active(
    webhook_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ep = db.get(WebhookEndpoint, webhook_id)
    if not ep or ep.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Webhook not found")
    ep.is_active = not ep.is_active
    db.add(ep)
    db.commit()
    db.refresh(ep)
    return ep


@router.post("/{webhook_id}/deliveries/{delivery_id}/retry", response_model=DeliveryOut)
def retry_webhook_delivery(
    webhook_id: int,
    delivery_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ep = db.get(WebhookEndpoint, webhook_id)
    if not ep or ep.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Webhook not found")
    orig = db.scalar(
        select(WebhookDelivery).where(
            WebhookDelivery.id == delivery_id,
            WebhookDelivery.webhook_id == webhook_id,
        )
    )
    if not orig:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Delivery not found")
    return deliver_webhook(
        db,
        ep,
        event_type=orig.event_type,
        payload={"retry_of_delivery_id": orig.id},
        dry_run=True,
    )


@router.delete("/{webhook_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_webhook(
    webhook_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ep = db.get(WebhookEndpoint, webhook_id)
    if not ep or ep.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Webhook not found")
    db.delete(ep)
    db.commit()


@router.get("/{webhook_id}/health")
def get_webhook_health(
    webhook_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ep = db.get(WebhookEndpoint, webhook_id)
    if not ep or ep.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Webhook not found")
    deliveries = list(
        db.scalars(
            select(WebhookDelivery)
            .where(WebhookDelivery.webhook_id == webhook_id)
            .order_by(WebhookDelivery.delivered_at.desc())
        ).all()
    )
    successful = sum(1 for d in deliveries if 200 <= d.status_code < 300)
    return {
        "webhook_id": ep.id,
        "is_active": ep.is_active,
        "total_deliveries": len(deliveries),
        "successful_deliveries": successful,
        "failed_deliveries": len(deliveries) - successful,
        "last_delivered_at": deliveries[0].delivered_at.isoformat() if deliveries else None,
    }
