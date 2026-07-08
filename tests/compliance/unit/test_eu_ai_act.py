"""Unit tests for the EU AI Act adapter."""

from pathlib import Path

from sap_cloud_sdk.compliance.profile.eu_ai_act import check
from sap_cloud_sdk.compliance.profile.loader import load_profile


FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


def test_check_returns_classification_result() -> None:
    profile = load_profile(FIXTURES / "profile-sample.yaml")
    result = check(profile)
    assert hasattr(result, "risk_level")
    assert hasattr(result, "triggers")
    assert hasattr(result, "exemptions_applied")
