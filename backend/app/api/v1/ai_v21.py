from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.ai_log import AIInteractionLog
from app.models.ai_v21 import AIEvaluationCase, AIGeneratedDraft, AIModelConfig
from app.models.challenge import (
    Challenge,
    ChallengeCategory,
    ChallengeDifficulty,
    ChallengeStatus,
)
from app.models.user import User, UserRole
from app.services.ai_governance import (
    generate_structured_draft,
    get_provider_health,
    run_evaluation_suite,
    sanitize_prompt_input,
    validate_generated_draft,
)

router = APIRouter(prefix="/ai/v2", tags=["AI Governance & Generation"])


class DraftGenerateRequest(BaseModel):
    draft_type: str = Field(pattern="^(coding|quiz|aptitude)$")
    topic: str = Field(min_length=2, max_length=120)
    difficulty: str = Field(default="medium", pattern="^(easy|medium|hard|expert)$")


class DraftReviewRequest(BaseModel):
    decision: str = Field(pattern="^(approved|rejected)$")
    review_notes: str = Field(default="", max_length=500)


class ModelConfigUpsertRequest(BaseModel):
    provider_name: str = Field(min_length=2, max_length=64)
    model_id: str = Field(min_length=2, max_length=120)
    is_enabled: bool = True
    max_tokens: int = Field(default=2048, ge=128, le=32768)
    temperature: float = Field(default=0.3, ge=0.0, le=2.0)
    cost_per_1k_input_usd: float = Field(default=0.0, ge=0.0)
    cost_per_1k_output_usd: float = Field(default=0.0, ge=0.0)
    timeout_seconds: int = Field(default=15, ge=1, le=120)


class EvaluationCaseCreateRequest(BaseModel):
    name: str = Field(min_length=3, max_length=160)
    task_type: str = Field(default="quiz", max_length=64)
    input_prompt: str = Field(min_length=3, max_length=2000)
    expected_keywords: list[str] = Field(default_factory=list)


@router.get("/providers/health")
def ai_provider_health(db: Session = Depends(get_db)):
    """Public-safe AI provider health and fallback readiness summary."""
    return get_provider_health(db)


@router.post("/drafts/generate", status_code=status.HTTP_201_CREATED)
def generate_ai_draft(
    payload: DraftGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate a validated challenge/quiz/aptitude draft for organizer approval."""
    clean_topic, injection_flagged = sanitize_prompt_input(payload.topic)
    generated = generate_structured_draft(payload.draft_type, clean_topic, payload.difficulty)
    quality_score, notes = validate_generated_draft(payload.draft_type, generated)
    if injection_flagged:
        notes.append("Prompt input contained suspicious override directives and was sanitized.")

    draft = AIGeneratedDraft(
        draft_type=payload.draft_type,
        title=generated.get("title", f"{clean_topic} Draft"),
        topic=clean_topic,
        difficulty=payload.difficulty,
        payload=generated,
        quality_score=quality_score,
        validation_notes=notes,
        status="pending_review",
        created_by_id=current_user.id,
    )
    db.add(draft)
    db.add(
        AIInteractionLog(
            user_id=current_user.id,
            action=f"draft_generate:{payload.draft_type}",
            provider="heuristic-local",
            prompt_summary=f"Topic={clean_topic}, difficulty={payload.difficulty}",
            response_payload={"quality_score": quality_score, "injection_flagged": injection_flagged},
        )
    )
    db.commit()
    db.refresh(draft)
    return {
        "id": draft.id,
        "draft_type": draft.draft_type,
        "title": draft.title,
        "topic": draft.topic,
        "difficulty": draft.difficulty,
        "quality_score": draft.quality_score,
        "validation_notes": draft.validation_notes,
        "status": draft.status,
        "payload": draft.payload,
        "injection_flagged": injection_flagged,
    }


@router.get("/drafts")
def list_ai_drafts(
    status_filter: str | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List AI-generated drafts (all for admins/org_admins, own drafts for users)."""
    q = select(AIGeneratedDraft).order_by(AIGeneratedDraft.created_at.desc())
    if current_user.role not in {UserRole.ADMIN, UserRole.ORG_ADMIN, UserRole.REVIEWER}:
        q = q.where(AIGeneratedDraft.created_by_id == current_user.id)
    if status_filter:
        q = q.where(AIGeneratedDraft.status == status_filter)
    drafts = db.scalars(q.limit(50)).all()
    return [
        {
            "id": d.id,
            "draft_type": d.draft_type,
            "title": d.title,
            "topic": d.topic,
            "difficulty": d.difficulty,
            "quality_score": d.quality_score,
            "validation_notes": d.validation_notes,
            "status": d.status,
            "published_challenge_id": d.published_challenge_id,
            "created_at": d.created_at.isoformat(),
        }
        for d in drafts
    ]


@router.post("/drafts/{draft_id}/review")
def review_ai_draft(
    draft_id: int,
    payload: DraftReviewRequest,
    reviewer: User = Depends(require_roles(UserRole.ADMIN, UserRole.ORG_ADMIN, UserRole.REVIEWER)),
    db: Session = Depends(get_db),
):
    """Approve or reject an AI draft; approval publishes it as a live Challenge."""
    draft = db.get(AIGeneratedDraft, draft_id)
    if not draft:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Draft not found")
    if draft.status != "pending_review":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Draft already reviewed")

    draft.status = payload.decision
    draft.review_notes = payload.review_notes
    draft.reviewed_by_id = reviewer.id
    draft.reviewed_at = datetime.now(UTC)

    if payload.decision == "approved":
        cat_map = {
            "coding": ChallengeCategory.CODING,
            "quiz": ChallengeCategory.QUIZ,
            "aptitude": ChallengeCategory.APTITUDE,
        }
        diff_map = {
            "easy": ChallengeDifficulty.EASY,
            "medium": ChallengeDifficulty.MEDIUM,
            "hard": ChallengeDifficulty.HARD,
            "expert": ChallengeDifficulty.EXPERT,
        }
        slug = f"ai-{draft.draft_type}-{draft.id}-{int(datetime.now(UTC).timestamp())}"
        challenge = Challenge(
            title=draft.title,
            slug=slug,
            description=str(draft.payload.get("description") or f"AI-generated {draft.topic} challenge"),
            category=cat_map.get(draft.draft_type, ChallengeCategory.QUIZ),
            difficulty=diff_map.get(draft.difficulty, ChallengeDifficulty.MEDIUM),
            status=ChallengeStatus.PUBLISHED,
            xp_reward=120,
            creator_id=reviewer.id,
            config=draft.payload,
        )
        db.add(challenge)
        db.flush()
        draft.published_challenge_id = challenge.id

    db.commit()
    return {
        "id": draft.id,
        "status": draft.status,
        "published_challenge_id": draft.published_challenge_id,
        "review_notes": draft.review_notes,
    }


@router.get("/models")
def list_model_configs(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    configs = db.scalars(select(AIModelConfig).order_by(AIModelConfig.provider_name)).all()
    return [
        {
            "id": c.id,
            "provider_name": c.provider_name,
            "model_id": c.model_id,
            "is_enabled": c.is_enabled,
            "max_tokens": c.max_tokens,
            "temperature": c.temperature,
            "cost_per_1k_input_usd": c.cost_per_1k_input_usd,
            "cost_per_1k_output_usd": c.cost_per_1k_output_usd,
            "timeout_seconds": c.timeout_seconds,
        }
        for c in configs
    ]


@router.post("/models", status_code=status.HTTP_201_CREATED)
def upsert_model_config(
    payload: ModelConfigUpsertRequest,
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    existing = db.scalar(select(AIModelConfig).where(AIModelConfig.model_id == payload.model_id))
    if existing:
        existing.provider_name = payload.provider_name
        existing.is_enabled = payload.is_enabled
        existing.max_tokens = payload.max_tokens
        existing.temperature = payload.temperature
        existing.cost_per_1k_input_usd = payload.cost_per_1k_input_usd
        existing.cost_per_1k_output_usd = payload.cost_per_1k_output_usd
        existing.timeout_seconds = payload.timeout_seconds
        existing.updated_at = datetime.now(UTC)
        cfg = existing
    else:
        cfg = AIModelConfig(**payload.model_dump())
        db.add(cfg)
    db.commit()
    db.refresh(cfg)
    return {"id": cfg.id, "model_id": cfg.model_id, "is_enabled": cfg.is_enabled}


@router.get("/cost-summary")
def ai_cost_summary(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    """Estimate token & cost usage across logged AI interactions."""
    total_requests = db.scalar(select(func.count(AIInteractionLog.id))) or 0
    by_provider = db.execute(
        select(AIInteractionLog.provider, func.count(AIInteractionLog.id))
        .group_by(AIInteractionLog.provider)
    ).all()
    configs = {c.provider_name: c for c in db.scalars(select(AIModelConfig)).all()}

    breakdown = []
    total_estimated_usd = 0.0
    for provider, count in by_provider:
        cfg = configs.get(provider)
        est_usd = 0.0
        if cfg:
            est_usd = round(count * (0.4 * cfg.cost_per_1k_input_usd + 0.6 * cfg.cost_per_1k_output_usd), 6)
        total_estimated_usd += est_usd
        breakdown.append({"provider": provider, "requests": int(count), "estimated_usd": est_usd})

    return {
        "total_requests": int(total_requests),
        "total_estimated_usd": round(total_estimated_usd, 6),
        "by_provider": breakdown,
    }


@router.post("/evaluations", status_code=status.HTTP_201_CREATED)
def create_evaluation_case(
    payload: EvaluationCaseCreateRequest,
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    case = AIEvaluationCase(
        name=payload.name,
        task_type=payload.task_type,
        input_prompt=payload.input_prompt,
        expected_keywords=payload.expected_keywords,
    )
    db.add(case)
    db.commit()
    db.refresh(case)
    return {"id": case.id, "name": case.name, "task_type": case.task_type}


@router.post("/evaluations/run")
def run_evaluations(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    return run_evaluation_suite(db)
