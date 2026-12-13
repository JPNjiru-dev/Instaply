"""Doctor must not mistake a planned download for an installed browser."""

import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "agent"))
import doctor


@pytest.mark.parametrize("installed", [False, True])
def test_chromium_check_requires_actual_executable(tmp_path, monkeypatch, installed):
    executable = tmp_path / "chromium"
    if installed:
        executable.touch()
    manager = MagicMock()
    manager.__enter__.return_value = SimpleNamespace(
        chromium=SimpleNamespace(executable_path=str(executable))
    )
    monkeypatch.setattr("playwright.sync_api.sync_playwright", lambda: manager)

    result = doctor.check_playwright_chromium()

    assert result.ok is installed
    if not installed:
        assert "install chromium" in result.fix
