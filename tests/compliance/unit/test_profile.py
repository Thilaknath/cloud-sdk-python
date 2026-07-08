"""Unit tests for :func:`sap_cloud_sdk.compliance.profile.load_profile`."""

from pathlib import Path

import pytest

from sap_cloud_sdk.compliance.exceptions import (
    PolicyLoadError,
    ProfileValidationError,
)
from sap_cloud_sdk.compliance.profile.loader import load_profile


FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


def test_load_valid_profile() -> None:
    profile = load_profile(FIXTURES / "profile-sample.yaml")
    assert profile.agent_name == "sample-agent"
    assert profile.risk_class == "high"
    assert profile.purpose.startswith("Test the SDK")
    assert "internal" in profile.data_categories
    assert profile.deployer == "platform"


def test_load_profile_missing_file(tmp_path: Path) -> None:
    with pytest.raises(PolicyLoadError):
        load_profile(tmp_path / "nope.yaml")


def test_load_profile_missing_id(tmp_path: Path) -> None:
    p = tmp_path / "bad.yaml"
    p.write_text("risk_class: high\nintended_purpose: x\n", encoding="utf-8")
    with pytest.raises(ProfileValidationError):
        load_profile(p)


def test_load_profile_invalid_risk_class(tmp_path: Path) -> None:
    p = tmp_path / "bad.yaml"
    p.write_text(
        "id: agent\nrisk_class: enormous\nintended_purpose: x\n",
        encoding="utf-8",
    )
    with pytest.raises(ProfileValidationError):
        load_profile(p)


def test_load_profile_missing_purpose(tmp_path: Path) -> None:
    p = tmp_path / "bad.yaml"
    p.write_text("id: agent\nrisk_class: minimal\n", encoding="utf-8")
    with pytest.raises(ProfileValidationError):
        load_profile(p)
