"""Compatibility wrapper for the legacy ``worker.autofill.llm`` path."""

import sys

from instaply.autofill import llm as _implementation

# Keep the legacy path bound to the same implementation and helper globals.
sys.modules[__name__] = _implementation
