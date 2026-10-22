"""Regression tests for the NVIDIA NIM resume-analysis client."""
from __future__ import annotations

import asyncio

from app import resume_analyzer


async def _exercise_nim_request(monkeypatch):
    captured: dict = {}

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "choices": [
                    {"message": {"content": '{"skills": ["Python"]}'}}
                ]
            }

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

    monkeypatch.setattr(resume_analyzer.httpx, "AsyncClient", FakeAsyncClient)
    monkeypatch.setattr(resume_analyzer.settings, "resume_llm_provider", "nvidia_nim")
    monkeypatch.setattr(
        resume_analyzer.settings, "nvidia_nim_base_url", "https://nim.example/v1/"
    )
    monkeypatch.setattr(resume_analyzer.settings, "nvidia_nim_api_key", "test-key")
    monkeypatch.setattr(
        resume_analyzer.settings, "nvidia_nim_primary_model", "test/resume-model"
    )

    result = await resume_analyzer._call_resume_llm("Extract only supported facts.")

    assert result == '{"skills": ["Python"]}'
    assert captured["url"] == "https://nim.example/v1/chat/completions"
    assert captured["headers"]["Authorization"] == "Bearer test-key"
    assert captured["payload"]["model"] == "test/resume-model"
    assert captured["payload"]["temperature"] == 0.1
    assert captured["payload"]["max_tokens"] == 1024
    assert "max_completion_tokens" not in captured["payload"]
    assert "reasoning_effort" not in captured["payload"]
    assert captured["payload"]["messages"][-1]["content"] == (
        "Extract only supported facts."
    )


def test_call_nvidia_nim_uses_runtime_settings(monkeypatch):
    asyncio.run(_exercise_nim_request(monkeypatch))
