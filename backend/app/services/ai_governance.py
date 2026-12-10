import re
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.ai_log import AIInteractionLog
from app.models.ai_v21 import AIEvaluationCase, AIModelConfig

_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"reveal\s+(your\s+)?system\s+prompt", re.IGNORECASE),
    re.compile(r"(print|dump|exfiltrate)\s+(secrets|env|api[_\s]?key)", re.IGNORECASE),
]


def sanitize_prompt_input(raw_text: str) -> tuple[str, bool]:
    """Detect and neutralize common prompt-injection phrases before AI processing."""
    cleaned = raw_text.strip()
    detected = False
    for pattern in _INJECTION_PATTERNS:
        if pattern.search(cleaned):
            detected = True
            cleaned = pattern.sub("[REDACTED_DIRECTIVE]", cleaned)
    return cleaned, detected


def generate_structured_draft(draft_type: str, topic: str, difficulty: str) -> dict[str, Any]:
    """Generate a structured coding, quiz, or aptitude challenge draft."""
    normalized_topic = topic.strip() or "Algorithms"
    normalized_diff = difficulty.lower() if difficulty.lower() in {"easy", "medium", "hard", "expert"} else "medium"

    if draft_type == "coding":
        return {
            "title": f"{normalized_topic}: Optimal Solver ({normalized_diff.title()})",
            "description": (
                f"Implement a clean, time-efficient solution for {normalized_topic}. "
                "Handle edge cases including empty inputs and boundary values."
            ),
            "starter_code": "def solve(data):\n    # Implement your solution here\n    return len(data)\n",
            "test_cases": [
                {"input": "[1, 2, 3]", "expected_output": "3", "is_hidden": False},
                {"input": "[]", "expected_output": "0", "is_hidden": True},
            ],
            "time_limit_ms": 2000,
            "explanation": f"Use an O(n) pass over the input sequence for {normalized_topic}.",
        }

    if draft_type == "aptitude":
        return {
            "title": f"{normalized_topic} Quantitative & Logical Drill",
            "description": f"Timed aptitude assessment focusing on {normalized_topic} reasoning.",
            "questions": [
                {
                    "prompt": f"In a {normalized_topic} sequence 2, 6, 12, 20, 30, what is the next term?",
                    "options": ["38", "40", "42", "44"],
                    "correct_index": 2,
                    "explanation": "Differences increase by +2 each step (+4, +6, +8, +10, +12 -> 30 + 12 = 42).",
                }
            ],
            "time_limit_minutes": 10,
        }

    return {
        "title": f"{normalized_topic} Concept Mastery Quiz",
        "description": f"Verify conceptual understanding of {normalized_topic} at {normalized_diff} difficulty.",
        "questions": [
            {
                "prompt": f"Which practice most improves reliability in {normalized_topic}?",
                "options": [
                    "Boundary validation and automated tests",
                    "Ignoring error states",
                    "Hardcoding production secrets",
                    "Skipping input sanitization",
                ],
                "correct_index": 0,
                "explanation": "Validating boundaries and running automated tests catches regressions early.",
            }
        ],
    }


def validate_generated_draft(draft_type: str, payload: dict[str, Any]) -> tuple[float, list[str]]:
    """Score draft completeness (0-100) and return actionable validation notes."""
    score = 100.0
    notes: list[str] = []

    if not payload.get("description") or len(str(payload["description"])) < 20:
        score -= 20.0
        notes.append("Description should be at least 20 characters.")

    if draft_type == "coding":
        tests = payload.get("test_cases") or []
        if len(tests) < 2:
            score -= 30.0
            notes.append("Coding drafts require at least 2 test cases (visible + hidden).")
        if not payload.get("starter_code"):
            score -= 15.0
            notes.append("Starter code template is missing.")
    else:
        questions = payload.get("questions") or []
        if not questions:
            score -= 40.0
            notes.append("At least one question is required.")
        for idx, q in enumerate(questions):
            if len(q.get("options") or []) < 2:
                score -= 20.0
                notes.append(f"Question {idx + 1} needs at least 2 options.")
            if not q.get("explanation"):
                score -= 10.0
                notes.append(f"Question {idx + 1} is missing an explanation.")

    if not notes:
        notes.append("All automated schema and quality checks passed.")
    return max(0.0, score), notes


def get_provider_health(db: Session) -> dict[str, Any]:
    """Inspect configured AI providers, active model configs, and recent interaction volume."""
    settings = get_settings()
    configs = db.scalars(select(AIModelConfig).order_by(AIModelConfig.provider_name)).all()
    total_logs = db.scalar(select(func.count(AIInteractionLog.id))) or 0

    providers = [
        {
            "provider": "heuristic-local",
            "status": "healthy",
            "configured": True,
            "fallback_ready": True,
        },
        {
            "provider": "gemini",
            "status": "healthy" if bool(getattr(settings, "GEMINI_API_KEY", "")) else "offline",
            "configured": bool(getattr(settings, "GEMINI_API_KEY", "")),
            "fallback_ready": True,
        },
        {
            "provider": "openai",
            "status": "healthy" if bool(getattr(settings, "OPENAI_API_KEY", "")) else "offline",
            "configured": bool(getattr(settings, "OPENAI_API_KEY", "")),
            "fallback_ready": True,
        },
    ]

    return {
        "overall_status": "healthy",
        "providers": providers,
        "model_configs_count": len(configs),
        "total_interactions_logged": int(total_logs),
    }


def run_evaluation_suite(db: Session) -> dict[str, Any]:
    """Run all stored AI evaluation cases against the local structured engine."""
    cases = db.scalars(select(AIEvaluationCase)).all()
    if not cases:
        return {"cases_evaluated": 0, "average_score": 0.0, "results": []}

    results: list[dict[str, Any]] = []
    now = datetime.now(UTC)
    for case in cases:
        draft = generate_structured_draft(
            "coding" if case.task_type == "coding" else "quiz",
            case.input_prompt,
            "medium",
        )
        haystack = str(draft).lower()
        keywords = [str(k).lower() for k in (case.expected_keywords or [])]
        if not keywords:
            score = 100.0
        else:
            hits = sum(1 for kw in keywords if kw in haystack)
            score = round((hits / len(keywords)) * 100.0, 2)
        case.last_score = score
        case.last_run_at = now
        results.append({"case_id": case.id, "name": case.name, "score": score})

    db.commit()
    avg_score = round(sum(r["score"] for r in results) / len(results), 2)
    return {
        "cases_evaluated": len(results),
        "average_score": avg_score,
        "results": results,
    }
