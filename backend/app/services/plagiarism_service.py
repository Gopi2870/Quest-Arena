import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.challenge import Submission

_TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*|\d+|==|!=|<=|>=|[^\s]")


def _tokenize(code: str) -> list[str]:
    stripped = re.sub(r"#.*|//.*", "", code)
    return _TOKEN_RE.findall(stripped)


def _shingles(tokens: list[str], k: int = 4) -> set[tuple[str, ...]]:
    if len(tokens) < k:
        return {tuple(tokens)} if tokens else set()
    return {tuple(tokens[i : i + k]) for i in range(len(tokens) - k + 1)}


def compute_code_similarity(code_a: str, code_b: str) -> float:
    """Compute Jaccard similarity over normalized 4-token code shingles (0.0 to 1.0)."""
    sa = _shingles(_tokenize(code_a))
    sb = _shingles(_tokenize(code_b))
    if not sa or not sb:
        return 0.0
    union = sa | sb
    if not union:
        return 0.0
    return round(len(sa & sb) / len(union), 4)


def check_challenge_similarity(
    db: Session,
    submission: Submission,
    *,
    threshold: float = 0.85,
) -> dict:
    """Compare a coding submission against peer submissions on the same challenge."""
    source = str((submission.payload or {}).get("code") or "")
    peers = db.scalars(
        select(Submission).where(
            Submission.challenge_id == submission.challenge_id,
            Submission.user_id != submission.user_id,
        )
    ).all()

    matches: list[dict] = []
    max_sim = 0.0
    for peer in peers:
        peer_code = str((peer.payload or {}).get("code") or "")
        if not peer_code.strip():
            continue
        sim = compute_code_similarity(source, peer_code)
        if sim > max_sim:
            max_sim = sim
        if sim >= threshold:
            matches.append(
                {
                    "peer_submission_id": peer.id,
                    "peer_user_id": peer.user_id,
                    "similarity": sim,
                }
            )

    matches.sort(key=lambda m: m["similarity"], reverse=True)
    return {
        "submission_id": submission.id,
        "challenge_id": submission.challenge_id,
        "peers_checked": len(peers),
        "max_similarity": max_sim,
        "flagged": len(matches) > 0,
        "threshold": threshold,
        "matches": matches[:10],
    }
