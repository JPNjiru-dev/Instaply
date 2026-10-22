"""Regression tests for NVIDIA NIM job-match scoring."""
from __future__ import annotations

import asyncio

from app import auto_apply


async def _exercise_match_score(monkeypatch, summary="Candidate summary"):
    captured: dict = {}

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"choices": [{"message": {"content": "87"}}]}

    class FakeAsyncClient:
        def __init__(self, *, timeout):
            captured["timeout"] = timeout

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return False

        async def post(self, url, *, headers, json):
            captured.update(url=url, headers=headers, payload=json)
            return FakeResponse()

    monkeypatch.setattr(auto_apply.httpx, "AsyncClient", FakeAsyncClient)
    monkeypatch.setattr(
        auto_apply.settings, "nvidia_nim_base_url", "https://nim.example/v1/"
    )
    monkeypatch.setattr(auto_apply.settings, "nvidia_nim_api_key", "test-key")
    monkeypatch.setattr(
        auto_apply.settings, "nvidia_nim_primary_model", "test/match-model"
    )

    score = await auto_apply._llm_match_score(
        "Data Analyst",
        "Must know SQL and reporting.",
        "Example Co",
        {"skills": ["SQL"], "titles_held": ["Analyst"], "summary": summary},
    )

    assert score == 87
    assert captured["url"] == "https://nim.example/v1/chat/completions"
    assert captured["headers"]["Authorization"] == "Bearer test-key"
    assert captured["payload"]["model"] == "test/match-model"
    assert captured["payload"]["messages"][0]["content"].endswith(
        "Return ONLY a number 0-100. No explanation. Just the number."
    )


def test_llm_match_score_uses_nvidia_nim_settings(monkeypatch):
    asyncio.run(_exercise_match_score(monkeypatch))


def test_llm_match_score_accepts_unknown_resume_summary(monkeypatch):
    """The resume extraction contract allows null for unsupported facts."""
    asyncio.run(_exercise_match_score(monkeypatch, summary=None))
