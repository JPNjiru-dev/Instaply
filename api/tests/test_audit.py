"""Verify audit() fires on sensitive actions with the right event names."""
from __future__ import annotations

from .conftest import make_jwt


def test_mcp_token_create_emits_audit(client, fake_db, monkeypatch, jwt_secret):
    from .conftest import FakeQuery
    fake_db.tables["mcp_tokens"] = FakeQuery(
        rows=[{
            "id": "123e4567-e89b-12d3-a456-426614174001", "label": "claude-desktop",
            "created_at": "2026-04-15T00:00:00Z",
            "expires_at": "2026-10-15T00:00:00Z",
        }]
    )
    events: list[tuple] = []
    from app import main as mainmod
    monkeypatch.setattr(
        mainmod, "audit",
        lambda uid, event, **kw: events.append((uid, event, kw)),
    )
    token = make_jwt("user-abc", jwt_secret)
    r = client.post(
        "/auth/mcp-tokens", json={"label": "claude-desktop"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200
    assert any(e[1] == "auth.mcp_token_created" for e in events)
    assert events[-1][0] == "user-abc"
    assert events[-1][2]["subject_id"] == "123e4567-e89b-12d3-a456-426614174001"


def test_mcp_token_revoke_emits_audit(client, fake_db, monkeypatch, jwt_secret):
    from .conftest import FakeQuery
    fake_db.tables["mcp_tokens"] = FakeQuery(rows=[])
    events: list[tuple] = []
    from app import main as mainmod
    monkeypatch.setattr(
        mainmod, "audit",
        lambda uid, event, **kw: events.append((uid, event, kw)),
    )
    token = make_jwt("user-abc", jwt_secret)
    r = client.delete(
        "/auth/mcp-tokens/123e4567-e89b-12d3-a456-426614174001",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200
    assert any(e[1] == "auth.mcp_token_revoked" for e in events)


def test_profile_update_emits_audit(client, fake_db, monkeypatch, jwt_secret):
    from .conftest import FakeQuery
    fake_db.tables["profiles"] = FakeQuery(rows=[])
    events: list[tuple] = []
    from app import main as mainmod
    monkeypatch.setattr(
        mainmod, "audit",
        lambda uid, event, **kw: events.append((uid, event, kw)),
    )
    token = make_jwt("user-abc", jwt_secret)
    r = client.patch(
        "/profile", json={"phone": "+15555550123"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200
    assert any(e[1] == "profile.updated" for e in events)
    assert events[-1][2]["meta"] == {"fields": ["phone"]}


def test_razorpay_bad_signature_emits_audit(client, fake_db, monkeypatch, jwt_secret):
    """Invalid payment signatures are audited without requests or credit writes."""
    events: list[tuple] = []
    from app import razorpay_webhook as razorpaymod
    monkeypatch.setattr(
        razorpaymod, "audit",
        lambda uid, event, **kw: events.append((uid, event, kw)),
    )
    from app import config as cfgmod
    monkeypatch.setattr(cfgmod.settings, "razorpay_key_secret", "test-wh-secret")
    def no_request(*args, **kwargs):
        raise AssertionError("Bad signatures must be rejected before provider requests")
    monkeypatch.setattr(razorpaymod.httpx, "AsyncClient", no_request)
    token = make_jwt("user-abc", jwt_secret)
    r = client.post(
        "/billing/verify-payment",
        json={"razorpay_order_id": "order-test", "razorpay_payment_id": "payment-test",
              "razorpay_signature": "deadbeef"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 401
    assert any(e[1] == "billing.razorpay_bad_signature" for e in events)
    assert events[-1][0] == "user-abc"
    assert fake_db.inserted == []
