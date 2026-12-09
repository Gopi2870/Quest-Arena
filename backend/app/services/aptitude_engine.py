import random
from typing import Any

APTITUDE_DOMAINS: dict[str, dict[str, str]] = {
    "numerical": {
        "name": "Numerical Reasoning",
        "description": "Percentages, ratios, sequences, and quantitative estimation.",
    },
    "logical": {
        "name": "Logical Reasoning",
        "description": "Pattern deduction, syllogisms, and conditional truth tables.",
    },
    "verbal": {
        "name": "Verbal Reasoning",
        "description": "Reading inference, analogies, and semantic precision.",
    },
    "analytical": {
        "name": "Analytical Reasoning",
        "description": "Constraint satisfaction, ordering, and multi-rule deduction.",
    },
    "data_interpretation": {
        "name": "Data Interpretation",
        "description": "Rates of change, tabular comparisons, and statistical averages.",
    },
}

_BUILTIN_APTITUDE_POOL: dict[str, list[dict[str, Any]]] = {
    "numerical": [
        {
            "id": "num-1",
            "prompt": "A service cuts latency from 250ms to 175ms. What is the percentage reduction?",
            "options": ["25%", "30%", "35%", "40%"],
            "correct_answer": "30%",
            "explanation": "(250 - 175) / 250 = 75 / 250 = 0.30 = 30%.",
        },
        {
            "id": "num-2",
            "prompt": "If 6 workers complete a batch in 14 hours, how many hours do 12 workers take at the same rate?",
            "options": ["5", "6", "7", "8"],
            "correct_answer": "7",
            "explanation": "Work is 6 * 14 = 84 worker-hours; 84 / 12 = 7 hours.",
        },
        {
            "id": "num-3",
            "prompt": "Find the next term in the sequence: 3, 7, 15, 31, 63, ...",
            "options": ["95", "125", "127", "129"],
            "correct_answer": "127",
            "explanation": "Each term follows 2*n + 1: 2*63 + 1 = 127.",
        },
    ],
    "logical": [
        {
            "id": "log-1",
            "prompt": "All compiled modules pass type-checking. Some API handlers are compiled modules. Which must be true?",
            "options": [
                "All API handlers pass type-checking",
                "Some API handlers pass type-checking",
                "No API handlers fail runtime checks",
                "All type-checked files are API handlers",
            ],
            "correct_answer": "Some API handlers pass type-checking",
            "explanation": "Because some API handlers belong to compiled modules and all compiled modules pass type-checking, those handlers must pass.",
        },
        {
            "id": "log-2",
            "prompt": "If 'deploy succeeds' implies 'health check is green', and 'health check is red', what follows?",
            "options": [
                "Deploy succeeded",
                "Deploy did not succeed",
                "Rollback failed",
                "Cannot be determined",
            ],
            "correct_answer": "Deploy did not succeed",
            "explanation": "By modus tollens (P -> Q, not Q => not P), deploy did not succeed.",
        },
    ],
    "verbal": [
        {
            "id": "ver-1",
            "prompt": "Choose the closest synonym for 'ephemeral' in systems architecture:",
            "options": ["Permanent", "Transient", "Monolithic", "Deterministic"],
            "correct_answer": "Transient",
            "explanation": "Ephemeral means short-lived or transient.",
        },
        {
            "id": "ver-2",
            "prompt": "Idempotent is to 'repeated safely' as immutable is to:",
            "options": ["Unchangeable", "Encrypted", "Asynchronous", "Scalable"],
            "correct_answer": "Unchangeable",
            "explanation": "Immutable means unable to be modified after creation.",
        },
    ],
    "analytical": [
        {
            "id": "ana-1",
            "prompt": "Tasks A, B, C, D run sequentially. B runs before A. D runs after A but before C. Which runs third?",
            "options": ["A", "B", "C", "D"],
            "correct_answer": "D",
            "explanation": "Order is B -> A -> D -> C, so D runs third.",
        },
        {
            "id": "ana-2",
            "prompt": "Three servers X, Y, Z handle 100, 150, 250 req/s. Removing Y reduces total capacity by what fraction?",
            "options": ["1/5", "3/10", "1/2", "2/5"],
            "correct_answer": "3/10",
            "explanation": "Total is 500 req/s; 150 / 500 = 3/10.",
        },
    ],
    "data_interpretation": [
        {
            "id": "dat-1",
            "prompt": "Daily active users grew from 1,200 (Mon) to 1,500 (Tue) to 1,800 (Wed). What is the 3-day average?",
            "options": ["1,400", "1,450", "1,500", "1,600"],
            "correct_answer": "1,500",
            "explanation": "(1200 + 1500 + 1800) / 3 = 1,500.",
        },
        {
            "id": "dat-2",
            "prompt": "If 40 errors occurred out of 8,000 requests, what is the error rate?",
            "options": ["0.05%", "0.5%", "2.0%", "5.0%"],
            "correct_answer": "0.5%",
            "explanation": "40 / 8000 = 0.005 = 0.5%.",
        },
    ],
}


def build_aptitude_questions(domain: str, count: int, db_items: list[Any] | None = None) -> list[dict[str, Any]]:
    pool: list[dict[str, Any]] = []
    if db_items:
        for item in db_items:
            pool.append(
                {
                    "id": f"qb-{item.id}",
                    "prompt": item.prompt,
                    "options": list(item.options or []),
                    "correct_answer": item.correct_answer,
                    "explanation": item.explanation,
                }
            )
    pool.extend(_BUILTIN_APTITUDE_POOL.get(domain, _BUILTIN_APTITUDE_POOL["numerical"]))
    sample_size = min(count, len(pool))
    return random.sample(pool, sample_size)


def recommend_next_difficulty(current: str, accuracy_percent: float) -> str:
    order = ["easy", "medium", "hard", "expert"]
    idx = order.index(current) if current in order else 1
    if accuracy_percent >= 85.0 and idx < len(order) - 1:
        return order[idx + 1]
    if accuracy_percent < 50.0 and idx > 0:
        return order[idx - 1]
    return order[idx]
