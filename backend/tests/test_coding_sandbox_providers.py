from app.services.coding_sandbox import (
    Judge0SandboxProvider,
    LocalPythonSandboxProvider,
    MockSandboxProvider,
    PistonSandboxProvider,
)
from app.services.quiz_engine import evaluate_quiz_submission


def test_sandbox_providers_and_quiz_variants():
    mock = MockSandboxProvider()
    r_mock = mock.execute("python", "print(1)", stdin="42")
    assert r_mock.stdout == "42"
    assert r_mock.provider == "mock"

    local = LocalPythonSandboxProvider()
    r_js = local.execute("javascript", "console.log(1)")
    assert r_js.exit_code == 1
    assert "supports 'python' only" in r_js.stderr

    r_timeout = local.execute("python", "import time; time.sleep(2)", timeout_seconds=1)
    assert r_timeout.exit_code == 124

    assert Judge0SandboxProvider.LANGUAGE_IDS["python"] == 71
    assert PistonSandboxProvider("https://emkc.org/api/v2/piston/").base_url.endswith("/piston")

    # Quiz multi-select + numeric + empty config
    score_empty, passed_empty, _ = evaluate_quiz_submission({}, {})
    assert score_empty == 100.0 and passed_empty is True

    cfg = {
        "passing_score": 50,
        "questions": [
            {"id": "m1", "type": "multi", "correct_answer": ["A", "C"], "points": 10},
            {"id": "n1", "type": "numeric", "correct_answer": "3.14", "points": 10},
        ],
    }
    score, passed, details = evaluate_quiz_submission(cfg, {"answers": {"m1": ["C", "A"], "n1": "3.14"}})
    assert score == 100.0
    assert passed is True
    assert details["correct_count"] == 2
