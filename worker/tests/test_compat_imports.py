"""Legacy module imports must expose and patch the canonical helper bindings."""
import importlib

import pytest


@pytest.mark.parametrize("legacy,canonical,helper", [
    ("worker.actions", "instaply.actions", "_fill_text"),
    ("worker.autofill.llm", "instaply.autofill.llm", "_resolve_api_key"),
])
def test_legacy_helper_patch_reaches_implementation(monkeypatch, legacy, canonical, helper):
    legacy_module = importlib.import_module(legacy)
    implementation = importlib.import_module(canonical)
    replacement = object()
    monkeypatch.setattr(legacy_module, helper, replacement)
    assert getattr(implementation, helper) is replacement
