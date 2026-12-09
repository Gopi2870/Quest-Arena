from app.workers.tasks import run_async_coding_evaluation


def test_worker_coding_evaluation_helper():
    res = run_async_coding_evaluation(
        {"test_cases": [{"input": "10\n", "expected_output": "20"}]},
        {"language": "python", "code": "print(int(input()) * 2)"},
    )
    assert res["passed"] is True
    assert res["score"] == 100.0
