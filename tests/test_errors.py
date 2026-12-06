"""Tests for QC Tone AI error hierarchy.

Covers the Phase 4 CloudError / SelectorDriftError subclass chain
per the error hierarchy contract in src/qcai/errors.py.
"""

import pytest

from qcai.errors import CloudError, QCToneAIError, SelectorDriftError


class TestErrorHierarchy:
    def test_cloud_error_inherits_from_qctoneai_error(self):
        """CloudError("x") is an instance of QCToneAIError."""
        err = CloudError("cloud failure")
        assert isinstance(err, QCToneAIError)

    def test_selector_drift_error_inherits_from_cloud_error(self):
        """SelectorDriftError("x") is an instance of CloudError."""
        err = SelectorDriftError("selector gone")
        assert isinstance(err, CloudError)

    def test_selector_drift_error_inherits_transitively_from_qctoneai_error(self):
        """SelectorDriftError("x") is an instance of QCToneAIError (transitively)."""
        err = SelectorDriftError("selector gone")
        assert isinstance(err, QCToneAIError)

    def test_cloud_error_caught_via_qctoneai_error(self):
        """CloudError can be raised and caught via except QCToneAIError."""
        with pytest.raises(QCToneAIError):
            raise CloudError("cloud failure")
