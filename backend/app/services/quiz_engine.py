from typing import Any


def evaluate_quiz_submission(config: dict[str, Any], payload: dict[str, Any]) -> tuple[float, bool, dict[str, Any]]:
    """Auto-grade quiz and aptitude submissions with optional negative marking."""
    questions = config.get("questions") or []
    answers = payload.get("answers") or {}
    passing_score = float(config.get("passing_score", 60.0))

    if not questions:
        return 100.0, True, {"message": "No questions configured; auto-passed.", "breakdown": []}

    earned_points = 0.0
    max_points = 0.0
    breakdown = []
    correct_count = 0

    for q in questions:
        qid = str(q.get("id"))
        points = float(q.get("points", 10))
        negative = float(q.get("negative_points", 0))
        qtype = str(q.get("type", "single"))
        expected = q.get("correct_answer")
        given = answers.get(qid)
        max_points += points

        is_correct = False
        if given is not None and given != "" and given != []:
            if qtype == "multi":
                expected_set = {str(x).strip().lower() for x in (expected or [])}
                given_set = {str(x).strip().lower() for x in (given if isinstance(given, list) else [given])}
                is_correct = expected_set == given_set
            elif qtype == "numeric":
                try:
                    is_correct = abs(float(given) - float(expected)) < 1e-6
                except (TypeError, ValueError):
                    is_correct = False
            else:
                is_correct = str(given).strip().lower() == str(expected).strip().lower()

            if is_correct:
                earned_points += points
                correct_count += 1
            elif negative > 0:
                earned_points -= negative

        breakdown.append(
            {
                "question_id": qid,
                "correct": is_correct,
                "expected": expected,
                "given": given,
                "explanation": q.get("explanation", ""),
            }
        )

    normalized_score = round(max(0.0, (earned_points / max_points) * 100.0), 2) if max_points > 0 else 0.0
    passed = normalized_score >= passing_score
    return normalized_score, passed, {
        "correct_count": correct_count,
        "total_questions": len(questions),
        "raw_points": round(earned_points, 2),
        "max_points": round(max_points, 2),
        "passing_score": passing_score,
        "breakdown": breakdown,
    }
