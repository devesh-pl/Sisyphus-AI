"""Offline fixtures exercise validation, bounded retry and navigation terminal rules."""
from experiments.navigation import decision, observe, play


def test_retry_preserves_invalid():
    attempts = []
    replies = iter(['{"name":"UP"}', '{"name":"LEFT"}'])
    assert decision(observe(3, 1, 4), 3, 1, attempts, lambda *_: (next(replies), {})) == "LEFT"
    assert attempts[0]["invalid"] and attempts[1]["attempt"] == 2


def test_retry_exhaustion():
    attempts = []
    assert decision(observe(1, 3, 4), 1, 3, attempts, lambda *_: ("bad", {})) is None
    assert len(attempts) == 2


def test_fixture():
    assert "LEFT" not in observe(0, 3, 4).legal_actions
    assert play(1, 3, lambda *_: "RIGHT") == "victory"
    assert play(3, 1, lambda *_: "LEFT") == "victory"
    assert play(1, 3, lambda *_: "LEAVE") == "leave"
