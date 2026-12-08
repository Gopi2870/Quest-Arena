from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.challenge import Challenge, ChallengeCategory, ChallengeDifficulty, ChallengeStatus
from app.models.user import User, UserRole

SEED_CHALLENGES = [
    {
        "title": "Sum of Two Titans",
        "description": "Read two space-separated integers from stdin and print their sum. Fast execution wins bonus XP!",
        "category": ChallengeCategory.CODING,
        "difficulty": ChallengeDifficulty.EASY,
        "xp_reward": 150,
        "time_limit_minutes": 10,
        "config": {
            "starter_code": "a, b = map(int, input().split())\nprint(a + b)\n",
            "test_cases": [
                {"input": "3 7\n", "expected_output": "10"},
                {"input": "42 58\n", "expected_output": "100"},
            ],
        },
    },
    {
        "title": "Palindrome Blade",
        "description": "Read a string from stdin and print YES if it is a palindrome, else NO.",
        "category": ChallengeCategory.CODING,
        "difficulty": ChallengeDifficulty.MEDIUM,
        "xp_reward": 250,
        "time_limit_minutes": 15,
        "config": {
            "starter_code": "s = input().strip()\nprint('YES' if s == s[::-1] else 'NO')\n",
            "test_cases": [
                {"input": "racecar\n", "expected_output": "YES"},
                {"input": "arena\n", "expected_output": "NO"},
            ],
        },
    },
    {
        "title": "System Architecture Blitz",
        "description": "60-second rapid-fire quiz on distributed systems, caching, and API design.",
        "category": ChallengeCategory.QUIZ,
        "difficulty": ChallengeDifficulty.MEDIUM,
        "xp_reward": 200,
        "time_limit_minutes": 5,
        "config": {
            "passing_score": 60,
            "questions": [
                {
                    "id": "q1",
                    "type": "single",
                    "prompt": "Which HTTP status code indicates a resource was successfully created?",
                    "options": ["200", "201", "204", "301"],
                    "correct_answer": "201",
                    "points": 10,
                },
                {
                    "id": "q2",
                    "type": "single",
                    "prompt": "Which data structure gives O(1) average lookup time?",
                    "options": ["Binary Tree", "Linked List", "Hash Table", "Stack"],
                    "correct_answer": "Hash Table",
                    "points": 10,
                },
                {
                    "id": "q3",
                    "type": "single",
                    "prompt": "In WebSockets, which protocol upgrade status code is returned?",
                    "options": ["101 Switching Protocols", "200 OK", "206 Partial Content", "302 Found"],
                    "correct_answer": "101 Switching Protocols",
                    "points": 10,
                },
            ],
        },
    },
    {
        "title": "Speed Logic Gauntlet",
        "description": "High-speed quantitative & pattern recognition sprint with negative marking!",
        "category": ChallengeCategory.APTITUDE,
        "difficulty": ChallengeDifficulty.HARD,
        "xp_reward": 300,
        "time_limit_minutes": 5,
        "config": {
            "passing_score": 60,
            "questions": [
                {
                    "id": "a1",
                    "type": "numeric",
                    "prompt": "Next number in sequence: 2, 6, 12, 20, 30, ?",
                    "correct_answer": "42",
                    "points": 10,
                    "negative_points": 2,
                },
                {
                    "id": "a2",
                    "type": "numeric",
                    "prompt": "If 5 workers build 5 modules in 5 minutes, how many minutes for 100 workers to build 100 modules?",
                    "correct_answer": "5",
                    "points": 10,
                    "negative_points": 2,
                },
            ],
        },
    },
    {
        "title": "HUD & Battle Interface Duel",
        "description": "Design a high-contrast esports tournament scoreboard HUD and submit your Figma/Dribbble link.",
        "category": ChallengeCategory.DESIGN,
        "difficulty": ChallengeDifficulty.MEDIUM,
        "xp_reward": 250,
        "time_limit_minutes": 45,
        "config": {"rubric": ["Contrast & Readability", "HUD Hierarchy", "Visual Polish"]},
    },
]


def ensure_seed_data(db: Session) -> int:
    """Seed starter arena quests if the challenges table is empty."""
    count = db.scalar(select(func.count(Challenge.id))) or 0
    if count > 0:
        return 0

    host = db.scalar(select(User).where(User.username == "arena_master"))
    if not host:
        host = User(
            email="master@questarena.gg",
            username="arena_master",
            full_name="Arena Master",
            hashed_password=hash_password("ArenaMaster!2026"),
            role=UserRole.ADMIN,
            xp=2400,
            level=5,
            streak_days=12,
        )
        db.add(host)
        db.flush()

    created = 0
    for idx, item in enumerate(SEED_CHALLENGES, start=1):
        ch = Challenge(
            title=item["title"],
            slug=f"quest-{idx}-{item['category'].value}",
            description=item["description"],
            category=item["category"],
            difficulty=item["difficulty"],
            status=ChallengeStatus.PUBLISHED,
            xp_reward=item["xp_reward"],
            time_limit_minutes=item["time_limit_minutes"],
            config=item["config"],
            creator_id=host.id,
        )
        db.add(ch)
        created += 1

    db.commit()
    return created
