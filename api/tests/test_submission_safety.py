"""Regression tests for the global automatic-submission kill switch."""
from __future__ import annotations

from .conftest import make_jwt


def _headers(user_id: str, secret: str) -> dict[str, str]:
    token = make_jwt(user_id, secret)
    return {"Authorization": f"Bearer {token}"}


def test_queue_application_is_blocked_when_auto_submit_disabled(
    client, fake_db, jwt_secret, monkeypatch
):
    from app import main

    monkeypatch.setattr(main.settings, "auto_submit_enabled", False)
    response = client.post(
        "/applications/queue",
        headers=_headers("user-123", jwt_secret),
        json={"job_id": "123e4567-e89b-12d3-a456-426614174000"},
    )

    assert response.status_code == 503
    assert "disabled" in response.json()["detail"].lower()
    assert fake_db.inserted == []


def test_manual_discovery_is_blocked_when_auto_submit_disabled(
    client, jwt_secret, monkeypatch
):
    from app import main

    monkeypatch.setattr(main.settings, "auto_submit_enabled", False)
    response = client.post(
        "/auto-apply/run-now",
        headers=_headers("user-123", jwt_secret),
    )

    assert response.status_code == 503
    assert "disabled" in response.json()["detail"].lower()


def test_legacy_approval_route_cannot_queue_submission_when_disabled(
    client, jwt_secret, monkeypatch
):
    from app import main

    monkeypatch.setattr(main.settings, "auto_submit_enabled", False)
    response = client.post(
        "/auto-apply/decide",
        headers=_headers("user-123", jwt_secret),
        json={"pending_id": "pending-1", "decision": "approved"},
    )

    assert response.status_code == 503
    assert "disabled" in response.json()["detail"].lower()


def test_cron_discovery_is_blocked_when_auto_submit_disabled(client, monkeypatch):
    from app import main

    monkeypatch.setattr(main.settings, "auto_submit_enabled", False)
    monkeypatch.setattr(main.settings, "cron_secret", "test-cron-secret")
    response = client.post(
        "/auto-apply/cron",
        headers={"Authorization": "Bearer test-cron-secret"},
    )

    assert response.status_code == 503
    assert "disabled" in response.json()["detail"].lower()
