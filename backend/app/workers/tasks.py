from app.core.database import SessionLocal
from app.models.notification import NotificationCategory
from app.services.coding_sandbox import evaluate_coding_submission
from app.services.notification_service import create_notification
from app.workers.celery_app import celery_app


def dispatch_notification_task(user_id: int, category: str, title: str, message: str, link: str = "") -> dict:
    """Create a notification synchronously or via Celery worker."""
    db = SessionLocal()
    try:
        notif = create_notification(
            db,
            user_id=user_id,
            category=NotificationCategory(category),
            title=title,
            message=message,
            link=link,
        )
        db.commit()
        return {"dispatched": notif is not None, "notification_id": notif.id if notif else None}
    finally:
        db.close()


def run_async_coding_evaluation(config: dict, payload: dict) -> dict:
    """Execute coding evaluation in worker context."""
    score, passed, feedback = evaluate_coding_submission(config, payload)
    return {"score": score, "passed": passed, "feedback": feedback}


if celery_app is not None:
    dispatch_notification_celery = celery_app.task(name="questarena.dispatch_notification")(dispatch_notification_task)
    evaluate_coding_celery = celery_app.task(name="questarena.evaluate_coding")(run_async_coding_evaluation)
