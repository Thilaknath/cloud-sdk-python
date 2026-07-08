"""Unit tests for the compliance exception hierarchy."""

from sap_cloud_sdk.compliance.exceptions import (
    AGTNotInstalledError,
    AnnexIVGenerationError,
    ComplianceError,
    PolicyLoadError,
    ProfileValidationError,
)


def test_exception_hierarchy() -> None:
    assert issubclass(PolicyLoadError, ComplianceError)
    assert issubclass(ProfileValidationError, ComplianceError)
    assert issubclass(AnnexIVGenerationError, ComplianceError)
    assert issubclass(AGTNotInstalledError, ComplianceError)


def test_exceptions_carry_message() -> None:
    exc = PolicyLoadError("boom")
    assert str(exc) == "boom"
