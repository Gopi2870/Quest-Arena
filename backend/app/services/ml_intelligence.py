import math
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.challenge import ChallengeCategory, Submission
from app.models.user import User
from app.services.ai_service import _call_llm_text
from app.services.code_quality import analyze_python_code

DIFFICULTY_WEIGHTS = {"easy": 0.0, "medium": 0.5, "hard": 1.1, "expert": 1.7}


def analyze_skill_gaps(db: Session, user: User) -> dict[str, Any]:
    """Compute per-category mastery and identify weakest skill areas from verified submissions."""
    subs = list(db.scalars(select(Submission).where(Submission.user_id == user.id)).all())
    categories = [c.value for c in ChallengeCategory]
    breakdown: dict[str, dict[str, Any]] = {}

    for cat in categories:
        cat_subs = [s for s in subs if s.category.value == cat]
        attempts = len(cat_subs)
        passed = sum(1 for s in cat_subs if s.passed)
        avg_score = round(sum(float(s.score) for s in cat_subs) / attempts, 1) if attempts > 0 else 0.0
        pass_rate = round((passed / attempts) * 100.0, 1) if attempts > 0 else 0.0
        mastery = round(0.6 * avg_score + 0.4 * pass_rate, 1) if attempts > 0 else 0.0
        breakdown[cat] = {
            "attempts": attempts,
            "passed": passed,
            "average_score": avg_score,
            "pass_rate_percent": pass_rate,
            "mastery_score": mastery,
        }

    weakest = min(categories, key=lambda c: breakdown[c]["mastery_score"])
    strongest = max(categories, key=lambda c: breakdown[c]["mastery_score"])
    return {
        "user_id": user.id,
        "total_submissions": len(subs),
        "weakest_category": weakest,
        "strongest_category": strongest,
        "categories": breakdown,
    }


def compute_adaptive_difficulty(db: Session, user: User) -> dict[str, Any]:
    """Recommend next difficulty tier based on recent rolling submission performance."""
    recent = list(
        db.scalars(
            select(Submission)
            .where(Submission.user_id == user.id)
            .order_by(Submission.submitted_at.desc())
            .limit(10)
        ).all()
    )
    if not recent:
        return {"recommended_difficulty": "easy", "rolling_pass_rate": 0.0, "sample_size": 0}

    pass_rate = sum(1 for s in recent if s.passed) / len(recent)
    avg_score = sum(float(s.score) for s in recent) / len(recent)
    if pass_rate >= 0.8 and avg_score >= 85:
        tier = "expert" if user.level >= 4 else "hard"
    elif pass_rate >= 0.55 and avg_score >= 65:
        tier = "medium"
    else:
        tier = "easy"

    return {
        "recommended_difficulty": tier,
        "rolling_pass_rate": round(pass_rate * 100.0, 1),
        "rolling_average_score": round(avg_score, 1),
        "sample_size": len(recent),
    }


def predict_performance(db: Session, user: User, category: str, difficulty: str) -> dict[str, Any]:
    """Predict pass probability using a logistic model over user mastery and difficulty."""
    gaps = analyze_skill_gaps(db, user)
    cat_stats = gaps["categories"].get(category, {"mastery_score": 0.0})
    mastery_norm = cat_stats["mastery_score"] / 100.0
    level_bonus = min(0.6, (user.level - 1) * 0.12)
    diff_penalty = DIFFICULTY_WEIGHTS.get(difficulty, 0.5)
    logit = 1.8 * mastery_norm + level_bonus - diff_penalty + 0.2
    prob = 1.0 / (1.0 + math.exp(-logit))
    return {
        "category": category,
        "difficulty": difficulty,
        "predicted_pass_probability": round(prob * 100.0, 1),
        "confidence": "high" if gaps["total_submissions"] >= 5 else "baseline",
    }


def explain_code(code: str, language: str = "python") -> dict[str, Any]:
    """Generate structured code explanation combining AST analysis with optional LLM narrative."""
    ast_report = analyze_python_code(code) if language.lower() == "python" else {"valid_syntax": True}
    provider, llm_text = _call_llm_text(f"Explain what this {language} code does concisely:\n{code}")
    summary = (
        llm_text
        if llm_text
        else (
            f"Analyzed {ast_report.get('non_blank_lines', len(code.splitlines()))} lines of {language} code: "
            f"{ast_report.get('functions', 0)} function(s), complexity estimate "
            f"{ast_report.get('cyclomatic_complexity_est', 1)}."
        )
    )
    return {"provider": provider, "summary": summary, "ast_metrics": ast_report}


def generate_challenge_draft(topic: str, category: str = "coding", difficulty: str = "medium") -> dict[str, Any]:
    """Generate a structured challenge draft ready for organizer review."""
    provider, _ = _call_llm_text(f"Draft a {difficulty} {category} challenge about {topic}.")
    config: dict[str, Any] = {}
    if category == "coding":
        config = {
            "starter_code": "def solve():\n    pass\n",
            "test_cases": [{"input": "1\n", "expected_output": "1"}],
        }
    elif category in ("quiz", "aptitude"):
        config = {
            "passing_score": 60,
            "questions": [
                {
                    "id": "q1",
                    "type": "single",
                    "prompt": f"Core concept in {topic}?",
                    "options": ["Option A", "Option B", "Option C", "Option D"],
                    "correct_answer": "Option A",
                    "points": 10,
                }
            ],
        }
    return {
        "provider": provider,
        "title": f"{topic.title()} Arena Quest",
        "description": f"Solve this {difficulty} {category} challenge focused on {topic}.",
        "category": category,
        "difficulty": difficulty,
        "xp_reward": 200 if difficulty in ("hard", "expert") else 120,
        "config": config,
    }


def build_learning_path_steps(target_category: str, goal: str) -> list[dict[str, Any]]:
    return [
        {"step": 1, "title": f"Foundations of {target_category.title()}", "difficulty": "easy", "completed": False},
        {"step": 2, "title": f"Timed Sprint: {goal}", "difficulty": "medium", "completed": False},
        {"step": 3, "title": f"Boss Battle: {target_category.title()} Mastery", "difficulty": "hard", "completed": False},
        {"step": 4, "title": "Live Arena Tournament Qualifier", "difficulty": "expert", "completed": False},
    ]


def generate_mentor_reply(db: Session, user: User, message: str) -> tuple[str, str]:
    gaps = analyze_skill_gaps(db, user)
    weakest = gaps["weakest_category"]
    provider, llm_text = _call_llm_text(
        f"You are QuestArena AI Mentor. Student is Level {user.level} ({user.xp} XP), "
        f"weakest category: {weakest}. Answer concisely: {message}"
    )
    if llm_text:
        return provider, llm_text
    reply = (
        f"You're currently Level {user.level} with {user.xp} XP. "
        f"Based on your verified submissions, your biggest growth opportunity is **{weakest}**. "
        f"For your question ('{message[:80]}'), try completing 2 medium {weakest} quests and reviewing the AST/rubric feedback."
    )
    return "heuristic", reply
