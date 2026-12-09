from app.models.challenge import (
    Challenge,
    ChallengeCategory,
    ChallengeDifficulty,
    ChallengeStatus,
    Submission,
    SubmissionStatus,
)


def test_design_assets_assignments_and_revision_requests(client, db_session):
    creator_reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "design_creator@questarena.dev",
            "username": "designcreator",
            "password": "Password123!",
            "full_name": "Design Creator",
        },
    )
    assert creator_reg.status_code == 201
    creator_id = creator_reg.json()["user"]["id"]
    creator_headers = {"Authorization": f"Bearer {creator_reg.json()['tokens']['access_token']}"}

    participant_reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "designer_v6@questarena.dev",
            "username": "designerv6",
            "password": "Password123!",
            "full_name": "Designer V6",
        },
    )
    assert participant_reg.status_code == 201
    participant_id = participant_reg.json()["user"]["id"]
    participant_headers = {"Authorization": f"Bearer {participant_reg.json()['tokens']['access_token']}"}

    ch = Challenge(
        title="Dashboard Redesign",
        slug="dashboard-redesign-v6",
        description="Submit high-contrast wireframe PDF and PNGs.",
        category=ChallengeCategory.DESIGN,
        difficulty=ChallengeDifficulty.MEDIUM,
        status=ChallengeStatus.PUBLISHED,
        creator_id=creator_id,
    )
    db_session.add(ch)
    db_session.flush()

    sub = Submission(
        challenge_id=ch.id,
        user_id=participant_id,
        category=ChallengeCategory.DESIGN,
        status=SubmissionStatus.PENDING,
        payload={"design_url": "https://example.com/wireframe.pdf"},
    )
    db_session.add(sub)
    db_session.commit()

    # Invalid MIME rejected
    bad_asset = client.post(
        f"/api/v1/designs/submissions/{sub.id}/assets",
        json={
            "file_name": "malware.exe",
            "mime_type": "application/x-msdownload",
            "file_size_bytes": 1024,
            "asset_url": "https://cdn.example.com/malware.exe",
        },
        headers=participant_headers,
    )
    assert bad_asset.status_code == 400

    # Valid v1 PNG + v2 PDF
    v1 = client.post(
        f"/api/v1/designs/submissions/{sub.id}/assets",
        json={
            "file_name": "screen-v1.png",
            "mime_type": "image/png",
            "file_size_bytes": 204800,
            "asset_url": "https://cdn.example.com/screen-v1.png",
            "notes": "Initial dark theme",
        },
        headers=participant_headers,
    )
    assert v1.status_code == 201
    assert v1.json()["version_number"] == 1

    v2 = client.post(
        f"/api/v1/designs/submissions/{sub.id}/assets",
        json={
            "file_name": "spec-v2.pdf",
            "mime_type": "application/pdf",
            "file_size_bytes": 512000,
            "asset_url": "https://cdn.example.com/spec-v2.pdf",
            "notes": "Updated typography scale",
        },
        headers=participant_headers,
    )
    assert v2.status_code == 201
    assert v2.json()["version_number"] == 2

    assets = client.get(f"/api/v1/designs/submissions/{sub.id}/assets")
    assert assets.status_code == 200
    assert len(assets.json()) == 2

    # Assign creator as evaluator and request revision
    assign = client.post(
        f"/api/v1/designs/submissions/{sub.id}/assign",
        json={"evaluator_id": creator_id},
        headers=creator_headers,
    )
    assert assign.status_code == 201

    my_assignments = client.get("/api/v1/designs/assignments/my", headers=creator_headers)
    assert my_assignments.status_code == 200
    assert len(my_assignments.json()) == 1

    rev = client.post(
        f"/api/v1/designs/submissions/{sub.id}/revision-request",
        json={
            "reason": "Increase contrast on secondary card labels.",
            "checklist": ["WCAG AA contrast >= 4.5:1", "Add mobile breakpoint"],
        },
        headers=creator_headers,
    )
    assert rev.status_code == 201

    history = client.get(f"/api/v1/designs/submissions/{sub.id}/reviews")
    assert history.status_code == 200
    assert len(history.json()["revision_requests"]) == 1
