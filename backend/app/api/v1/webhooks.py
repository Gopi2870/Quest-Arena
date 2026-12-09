import secrets
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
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


@router.post("", response_model=WebhookCreatedOut, status_code=status.HTTP_201_CREATED)
def create_webhook(
    payload: WebhookCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    secret = f"whsec_{secrets.token_hex(16)}"
    ep = WebhookEndpoint(
        user_id=current_user.id,
        url=payload.url,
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
