"""Compatibility wrapper for the legacy ``worker.actions`` import path."""

import sys

from instaply import actions as _implementation

# Share bindings too: legacy callers patch helpers used by execute_decisions.
sys.modules[__name__] = _implementation
