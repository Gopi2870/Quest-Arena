from app.services.code_quality import analyze_python_code


def _reg(client, email, username):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    return {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_ast_code_quality_analyzer_and_execution_job(client):
    good = analyze_python_code('def solve(x):\n    """Double x."""\n    return x * 2\n')
    assert good["valid_syntax"] is True
    assert good["functions"] == 1
    assert good["docstrings"] == 1
    assert good["quality_score"] == 100

    risky = analyze_python_code("eval('1+1')\n")
    assert "eval" in risky["flagged_calls"]
    assert risky["quality_score"] < 100

    bad = analyze_python_code("def broken(:\n")
    assert bad["valid_syntax"] is False

    h = _reg(client, "cq@questarena.dev", "cquser")
    ch = client.post(
        "/api/v1/challenges",
        json={
            "title": "Triple Input",
            "description": "Print 3x input integer.",
            "category": "coding",
            "config": {"test_cases": [{"input": "5\n", "expected_output": "15"}]},
        },
        headers=h,
    ).json()

    sub = client.post(
        f"/api/v1/challenges/{ch['id']}/submissions",
        json={"payload": {"language": "python", "code": "print(int(input()) * 3)"}},
        headers=h,
    ).json()
    assert "code_quality" in sub["feedback"]

    job = client.get(f"/api/v1/challenges/submissions/{sub['id']}/execution-job", headers=h)
    assert job.status_code == 200
    assert job.json()["status"] == "completed"

    analytics = client.get(f"/api/v1/challenges/{ch['id']}/analytics")
    assert analytics.status_code == 200
    assert analytics.json()["pass_rate_percent"] == 100.0
