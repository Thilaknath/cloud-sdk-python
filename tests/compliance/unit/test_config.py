"""Unit tests for :class:`ComplianceConfig`."""

from pathlib import Path

import pytest

from sap_cloud_sdk.compliance.config import ComplianceConfig


def test_config_requires_agent_name() -> None:
    with pytest.raises(ValueError):
        ComplianceConfig(agent_name="")


def test_config_rejects_invalid_characters() -> None:
    with pytest.raises(ValueError):
        ComplianceConfig(agent_name="bad name!")


def test_config_accepts_valid_agent_name() -> None:
    cfg = ComplianceConfig(agent_name="valid.agent-01")
    assert cfg.agent_name == "valid.agent-01"


def test_config_coerces_paths() -> None:
    cfg = ComplianceConfig(
        agent_name="agent",
        policy_file="policies/sample.yaml",
        profile_file="policies/profile-sample.yaml",
    )
    assert isinstance(cfg.policy_file, Path)
    assert isinstance(cfg.profile_file, Path)


def test_config_defaults() -> None:
    cfg = ComplianceConfig(agent_name="agent")
    assert cfg.prompt_injection_detection is True
    assert cfg.fail_closed is True
    assert cfg.policy_file is None
    assert cfg.profile_file is None
    assert cfg.injection_sensitivity == "balanced"


def test_config_accepts_valid_injection_sensitivity() -> None:
    for level in ("low", "balanced", "high"):
        cfg = ComplianceConfig(agent_name="agent", injection_sensitivity=level)  # type: ignore[arg-type]
        assert cfg.injection_sensitivity == level


def test_config_rejects_invalid_injection_sensitivity() -> None:
    with pytest.raises(ValueError):
        ComplianceConfig(agent_name="agent", injection_sensitivity="paranoid")  # type: ignore[arg-type]
