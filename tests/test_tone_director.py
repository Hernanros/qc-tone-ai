"""Tests for ToneDirector.

# Wave 1 (plan 03-02) adds mocked Anthropic client tests. NEVER call real API.

Wave 0 scope: stub sanity tests only.
"""

import pytest

from qcai.tone_director import ToneDirector


class TestToneDirectorStub:
    """Wave 0 sanity tests — stub raises NotImplementedError."""

    def test_stub_raises(self):
        """ToneDirector.generate must raise NotImplementedError in Wave 0."""
        with pytest.raises(NotImplementedError):
            ToneDirector().generate("test", None)

    def test_instantiation_no_error(self):
        """ToneDirector can be instantiated without an API key."""
        director = ToneDirector()
        assert director is not None

    def test_model_stored(self):
        """Model name is stored on the instance."""
        director = ToneDirector(model="claude-haiku-4-5-20251001")
        assert director._model == "claude-haiku-4-5-20251001"

    def test_no_anthropic_client_created(self):
        """Wave 0: no anthropic client is created at init time."""
        # If ToneDirector __init__ tried to instantiate anthropic.Anthropic()
        # without a key it would raise an exception. Confirm it does not.
        director = ToneDirector(api_key=None)
        assert not hasattr(director, "_client") or director.__dict__.get("_client") is None
