"""Actual API preflights with dummy configuration and no listening service."""
import os
from pathlib import Path
import subprocess
import sys


def test_staging_origin_replaces_defaults_without_enabling_submission(tmp_path):
    env = {key: value for key, value in os.environ.items() if key.upper() in {
        "SYSTEMROOT", "WINDIR", "PATH", "TEMP", "TMP", "USERPROFILE",
        "APPDATA", "LOCALAPPDATA", "PYTHONPATH",
    }}
    env.update(
        CORS_ALLOWED_ORIGINS='["https://preview.example.invalid"]',
        AUTO_SUBMIT_ENABLED="false", PYTHON_DOTENV_DISABLED="1",
    )
    env["PYTHONPATH"] = os.pathsep.join(filter(None, [
        str(Path(__file__).resolve().parents[1]), env.get("PYTHONPATH", ""),
    ]))
    code = '''
from fastapi.testclient import TestClient
from app.main import app
from app.config import settings
assert settings.auto_submit_enabled is False
assert settings.cors_allowed_origins == ["https://preview.example.invalid"]
with TestClient(app) as client:
    allowed = client.options("/health", headers={
        "Origin": "https://preview.example.invalid", "Access-Control-Request-Method": "GET"})
    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == "https://preview.example.invalid"
    rejected = client.options("/health", headers={
        "Origin": "https://other.example.invalid", "Access-Control-Request-Method": "GET"})
    assert rejected.status_code == 400
    assert "access-control-allow-origin" not in rejected.headers
'''
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=tmp_path, env=env,
        capture_output=True, timeout=45,
    )
    assert result.returncode == 0, "Staging CORS preflight regression failed"
