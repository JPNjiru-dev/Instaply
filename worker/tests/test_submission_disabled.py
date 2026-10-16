"""Safety tests for the native worker's default-off submit boundary."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from worker import orchestrator as orch


@pytest.mark.asyncio
async def test_run_job_dry_runs_and_holds_for_review_when_submit_disabled(monkeypatch):
    monkeypatch.setattr(orch, "AUTO_SUBMIT_ENABLED", False)
    fake_db = object()
    monkeypatch.setattr(orch, "_db", lambda: fake_db)
    monkeypatch.setattr(
        orch,
        "_load_job",
        lambda _db, _job_id: {
            "source": "greenhouse",
            "company_slug": "example-co",
            "apply_url": "https://boards.greenhouse.io/example/jobs/1",
            "company_name": "Example Co",
            "title": "Analyst",
        },
    )
    monkeypatch.setattr(orch, "_load_profile", lambda _db, _user_id: object())
    monkeypatch.setattr(
        orch, "_load_user_preferences", lambda _db, _user_id: {"review_before_send": False}
    )
    monkeypatch.setattr(orch, "_download_resume", lambda _db, _user_id, _tmpdir: None)
    monkeypatch.setattr(orch, "SupabaseAnswerCache", lambda _db: object())
    monkeypatch.setattr(orch, "CerebrasClient", lambda: object())

    report = orch.ExecutionReport(filled=2, submitted=False, outcomes=[])
    artifacts = SimpleNamespace(
        report=report,
        decisions=[],
        needs_review=[],
        screenshot_bytes=None,
        dom_html="",
    )
    captured: dict = {}

    async def fake_browser(*_args, **kwargs):
        captured["dry_run"] = kwargs["dry_run"]
        return artifacts

    monkeypatch.setattr(orch, "_run_browser", fake_browser)
    monkeypatch.setattr(orch, "_upload_artifacts", lambda _db, _app_id, _art: None)

    def fake_write_status(_db, _app_id, status, **kwargs):
        captured["status"] = status
        captured["write_kwargs"] = kwargs

    monkeypatch.setattr(orch, "_write_status", fake_write_status)

    await orch.run_job(
        {"id": "application-1", "user_id": "user-1", "job_id": "job-1"},
        limiter=orch.CompanyLimiter(),
    )

    assert captured["dry_run"] is True
    assert captured["status"] == orch.REVIEW_HOLD_STATUS
    assert captured["write_kwargs"]["error_message"] == "automatic_submission_disabled"
    assert captured["write_kwargs"]["completed"] is False
