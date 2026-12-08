from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.challenge import Challenge, ChallengeParticipation, ChallengeStatus, ParticipationStatus
from app.models.user import User


def _call_llm_text(prompt: str) -> tuple[str, str]:
    """Call configured LLM provider (OpenAI or Gemini) or fall back to heuristic."""
    settings = get_settings()
    provider = settings.AI_PROVIDER.lower()

    if provider == "openai" and settings.OPENAI_API_KEY:
        try:
            with httpx.Client(timeout=15) as client:
                r = client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                    json={
                        "model": settings.OPENAI_MODEL,
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0.4,
                    },
                )
                r.raise_for_status()
                return "openai", r.json()["choices"][0]["message"]["content"]
        except httpx.HTTPError:
            pass

    if provider == "gemini" and settings.GEMINI_API_KEY:
        try:
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
            )
            with httpx.Client(timeout=15) as client:
                r = client.post(url, json={"contents": [{"parts": [{"text": prompt}]}]})
                r.raise_for_status()
                text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                return "gemini", text
        except (httpx.HTTPError, KeyError, IndexError):
            pass

    return "heuristic", ""


def recommend_challenges(db: Session, user: User, limit: int = 5) -> list[dict[str, Any]]:
    completed_ids = set(
        db.scalars(
            select(ChallengeParticipation.challenge_id).where(
                ChallengeParticipation.user_id == user.id,
                ChallengeParticipation.status == ParticipationStatus.COMPLETED,
            )
        ).all()
    )
    candidates = list(
        db.scalars(
            select(Challenge).where(
                Challenge.status == ChallengeStatus.PUBLISHED,
                Challenge.is_private.is_(False),
            )
        ).all()
    )

    preferred_diff = "easy" if user.xp < 300 else "medium" if user.xp < 1200 else "hard"
    scored = []
    for ch in candidates:
        if ch.id in completed_ids:
            continue
        score = 50.0
        reasons = []
        if ch.difficulty.value == preferred_diff:
            score += 30.0
            reasons.append(f"Matches your Level {user.level} ({preferred_diff}) progression")
        else:
            reasons.append(f"Expands your {ch.category.value} skills")
        score += min(20.0, ch.xp_reward / 25.0)
        scored.append(
            {
                "challenge_id": ch.id,
                "title": ch.title,
                "category": ch.category.value,
                "difficulty": ch.difficulty.value,
                "xp_reward": ch.xp_reward,
                "match_score": round(min(99.0, score), 1),
                "reason": "; ".join(reasons),
            }
        )

    scored.sort(key=lambda x: x["match_score"], reverse=True)
    return scored[:limit]


def generate_feedback(category: str, challenge_prompt: str, submission_text: str) -> dict[str, Any]:
    provider, llm_text = _call_llm_text(
        f"Provide concise, actionable coaching feedback for a {category} challenge.\n"
        f"Prompt: {challenge_prompt}\nSubmission:\n{submission_text}"
    )
    if llm_text:
        return {"provider": provider, "feedback": llm_text, "suggestions": ["Review edge cases and complexity."]}

    suggestions = []
    text_lower = submission_text.lower()
    if category == "coding":
        if "print" not in text_lower and "return" not in text_lower:
            suggestions.append("Ensure your solution prints or returns the expected output format.")
        if "for " in text_lower or "while " in text_lower:
            suggestions.append("Verify loop bounds and time complexity on large inputs.")
        suggestions.append("Test boundary inputs (empty, zero, negative, or max constraints).")
    elif category == "design":
        suggestions.append("Check visual hierarchy, contrast ratio (WCAG AA), and clear primary CTA.")
        suggestions.append("Document user flow edge cases such as empty and error states.")
    else:
        suggestions.append("Double-check units, negative marking rules, and eliminate obviously wrong options first.")

    return {
        "provider": "heuristic",
        "feedback": f"Analyzed your {category} attempt ({len(submission_text)} chars). Focus on precision and edge cases.",
        "suggestions": suggestions,
    }


def generate_quiz_questions(topic: str, difficulty: str = "medium", count: int = 3) -> dict[str, Any]:
    provider, llm_text = _call_llm_text(
        f"Generate {count} {difficulty} multiple-choice quiz questions about {topic}."
    )
    questions = []
    for i in range(1, count + 1):
        questions.append(
            {
                "id": f"ai_q{i}",
                "type": "single",
                "prompt": f"[{difficulty.title()}] {topic}: Key concept check #{i}?",
                "options": [
                    f"Core principle {i}A",
                    f"Core principle {i}B",
                    f"Core principle {i}C",
                    f"Core principle {i}D",
                ],
                "correct_answer": f"Core principle {i}A",
                "points": 10,
                "explanation": llm_text[:200] if llm_text else f"Principle {i}A directly addresses {topic}.",
            }
        )
    return {"provider": provider, "topic": topic, "difficulty": difficulty, "questions": questions}
