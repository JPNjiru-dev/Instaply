"""Provider and route regressions; all external IO is replaced with fakes."""
import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import httpx
import pytest
from fastapi import HTTPException

from app import resume_analyzer as resume, auto_apply
from app.config import Settings


EXTRACTED = {
    "skills": ["SQL"], "experience_years": None,
    "education": {"degree": None, "major": None, "school": None},
    "industries": [], "titles_held": [], "certifications": [], "summary": None,
}


def test_api_import_without_provider_credentials(tmp_path):
    env = os.environ.copy()
    env.pop("NVIDIA_NIM_API_KEY", None)
    env.pop("OPENAI_API_KEY", None)
    env["AUTO_SUBMIT_ENABLED"] = "false"
    env["PYTHONPATH"] = os.pathsep.join(filter(None, [
        str(Path(__file__).resolve().parents[1]), env.get("PYTHONPATH", ""),
    ]))
    # Empty working directory prevents settings from reading any real .env.
    result = subprocess.run(
        [sys.executable, "-c", "from app.main import app; assert app is not None"],
        cwd=tmp_path, env=env, capture_output=True, timeout=30,
    )
    assert result.returncode == 0, "API import without provider credentials failed"


def test_settings_start_without_provider_keys(monkeypatch):
    monkeypatch.delenv("NVIDIA_NIM_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("RESUME_LLM_PROVIDER", raising=False)
    settings = Settings(_env_file=None)
    assert settings.nvidia_nim_api_key == settings.openai_api_key == ""
    assert settings.resume_llm_provider == "openai"
    assert settings.auto_submit_enabled is False


def test_openai_request(monkeypatch):
    captured = {}
    class Client:
        def __init__(self, **kwargs):
            pass
        async def __aenter__(self):
            return self
        async def __aexit__(self, *args):
            pass
        async def post(self, url, *, headers, json):
            captured.update(url=url, headers=headers, payload=json)
            return httpx.Response(200, request=httpx.Request("POST", url),
                                  json={"choices": [{"message": {"content": "{}"}}]})
    monkeypatch.setattr(resume.httpx, "AsyncClient", Client)
    monkeypatch.setattr(resume.settings, "resume_llm_provider", "openai")
    monkeypatch.setattr(resume.settings, "openai_api_key", "test-placeholder")
    monkeypatch.setattr(resume.settings, "resume_openai_model", "gpt-5.6-terra")
    monkeypatch.setattr(resume.settings, "nvidia_nim_api_key", "")
    assert asyncio.run(resume._call_resume_llm("facts only")) == "{}"
    assert captured["url"] == "https://api.openai.com/v1/chat/completions"
    assert captured["headers"]["Authorization"] == "Bearer test-placeholder"
    assert captured["payload"]["model"] == "gpt-5.6-terra"
    assert captured["payload"]["max_completion_tokens"] == 1024
    assert captured["payload"]["reasoning_effort"] == "none"
    assert "temperature" not in captured["payload"]
    assert captured["payload"]["messages"][-1]["content"] == "facts only"


@pytest.mark.parametrize("provider", ["openai", "nvidia_nim", "unsupported"])
def test_missing_credentials_never_construct_http_client(monkeypatch, provider):
    monkeypatch.setattr(resume.settings, "resume_llm_provider", provider)
    monkeypatch.setattr(resume.settings, "openai_api_key", "")
    monkeypatch.setattr(resume.settings, "nvidia_nim_api_key", "")
    def forbidden(**kwargs):
        pytest.fail("HTTP client must not be constructed")
    monkeypatch.setattr(resume.httpx, "AsyncClient", forbidden)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(resume._call_resume_llm("facts"))
    assert exc.value.status_code == 503


def test_nim_job_matching_missing_key(monkeypatch):
    monkeypatch.setattr(auto_apply.settings, "nvidia_nim_api_key", "")
    def forbidden(**kwargs):
        pytest.fail("HTTP client must not be constructed")
    monkeypatch.setattr(auto_apply.httpx, "AsyncClient", forbidden)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(auto_apply._llm_match_score("Analyst", "SQL", "Example", {}))
    assert exc.value.status_code == 503


def test_discovery_missing_nim_key_fails_before_scraping(monkeypatch):
    monkeypatch.setattr(auto_apply.settings, "nvidia_nim_api_key", "")
    async def forbidden(*args):
        pytest.fail("Discovery must not make requests without matching credentials")
    monkeypatch.setattr(auto_apply, "_scrape_for_targets_multi", forbidden)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(auto_apply._discover_for_user(None, "user", ["Analyst"], [], {}, 70))
    assert exc.value.status_code == 503


@pytest.fixture
def resume_db(monkeypatch):
    class DB:
        saved = None
        storage = SimpleNamespace(from_=lambda _: SimpleNamespace(download=lambda _: b"resume"))
        def table(self, name):
            self.name = name
            return self
        def select(self, *args): return self
        def eq(self, *args): return self
        def limit(self, *args): return self
        def single(self): return self
        def update(self, data):
            self.saved = data
            return self
        def execute(self):
            if self.name == "resumes":
                return SimpleNamespace(data=[{"storage_path": "fake", "file_name": "resume.txt"}])
            return SimpleNamespace(data={"extracted_skills": EXTRACTED})
    db = DB()
    monkeypatch.setattr(resume, "service_client", lambda: db)
    monkeypatch.setattr(resume, "_extract_resume_text", lambda *args: "Supported resume facts. " * 5)
    return db


def test_response_shapes_and_persistence(monkeypatch, resume_db):
    async def generate(prompt):
        assert "Use ONLY facts explicitly supported" in prompt
        return json.dumps(EXTRACTED)
    monkeypatch.setattr(resume, "_call_resume_llm", generate)
    result = asyncio.run(resume.analyze_resume(None, "user"))
    assert result == {"ok": True, "file_name": "resume.txt",
                      "text_length": len("Supported resume facts. " * 5), "extracted": EXTRACTED}
    assert resume_db.saved["extracted_skills"] == EXTRACTED
    assert resume_db.saved["resume_text"] == "Supported resume facts. " * 5
    assert asyncio.run(resume.get_skills("user")) == {"extracted_skills": EXTRACTED}


def test_http_response_envelopes(monkeypatch, resume_db):
    from fastapi.testclient import TestClient
    from app.main import app

    async def generate(prompt):
        return json.dumps(EXTRACTED)

    monkeypatch.setattr(resume, "_call_resume_llm", generate)
    monkeypatch.setitem(app.dependency_overrides, resume.current_user_id, lambda: "user")
    with TestClient(app) as client:
        response = client.post("/profile/analyze-resume")
        assert response.status_code == 200
        assert response.json() == {
            "ok": True, "file_name": "resume.txt",
            "text_length": len("Supported resume facts. " * 5), "extracted": EXTRACTED,
        }
        response = client.get("/profile/skills")
        assert response.status_code == 200
        assert response.json() == {"extracted_skills": EXTRACTED}


@pytest.mark.parametrize("provider", ["openai", "nvidia_nim"])
def test_http_missing_credentials_returns_controlled_error(monkeypatch, resume_db, provider):
    from fastapi.testclient import TestClient
    from app.main import app

    monkeypatch.setattr(resume.settings, "resume_llm_provider", provider)
    monkeypatch.setattr(resume.settings, "openai_api_key", "")
    monkeypatch.setattr(resume.settings, "nvidia_nim_api_key", "")
    monkeypatch.setitem(app.dependency_overrides, resume.current_user_id, lambda: "user")
    with TestClient(app) as client:
        response = client.post("/profile/analyze-resume")
    assert response.status_code == 503
    assert response.json() == {"detail": "Resume analysis provider is not configured"}
    assert resume_db.saved is None


@pytest.mark.parametrize("years", [0, 3, 3.5, None])
def test_valid_experience_numbers_preserve_original_values(monkeypatch, resume_db, years):
    extracted = {**EXTRACTED, "experience_years": years}
    async def generate(prompt):
        return json.dumps(extracted)
    monkeypatch.setattr(resume, "_call_resume_llm", generate)
    result = asyncio.run(resume.analyze_resume(None, "user"))
    assert result["extracted"] == extracted
    assert type(result["extracted"]["experience_years"]) is type(years)


@pytest.mark.parametrize("payload", ["not json", "[]", "null", "{}",
    json.dumps({**EXTRACTED, "skills": "SQL"}),
    json.dumps({**EXTRACTED, "skills": [42]}),
    json.dumps({**EXTRACTED, "education": []}),
    json.dumps({**EXTRACTED, "experience_years": True}),
    json.dumps({**EXTRACTED, "experience_years": -1}),
    json.dumps({**EXTRACTED, "experience_years": float("nan")}),
    json.dumps({**EXTRACTED, "summary": 42})])
def test_malformed_extraction_never_persists(monkeypatch, resume_db, payload):
    async def generate(prompt): return payload
    monkeypatch.setattr(resume, "_call_resume_llm", generate)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(resume.analyze_resume(None, "user"))
    assert exc.value.status_code == 502
    assert resume_db.saved is None


def test_provider_error_is_sanitized(monkeypatch, resume_db):
    async def generate(prompt): raise RuntimeError("credential-must-not-leak")
    monkeypatch.setattr(resume, "_call_resume_llm", generate)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(resume.analyze_resume(None, "user"))
    assert exc.value.status_code == 502
    assert "credential-must-not-leak" not in exc.value.detail
    assert resume_db.saved is None
