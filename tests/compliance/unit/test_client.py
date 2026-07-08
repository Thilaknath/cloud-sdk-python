"""Unit tests for :func:`sap_cloud_sdk.compliance.create_client`."""

from pathlib import Path
from unittest.mock import patch

import pytest

from sap_cloud_sdk.compliance.client import ComplianceClient, create_client
from sap_cloud_sdk.compliance.config import ComplianceConfig
from sap_cloud_sdk.compliance.exceptions import AGTNotInstalledError


FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


def test_create_client_requires_agent_name() -> None:
    with pytest.raises(ValueError):
        create_client()


def test_create_client_raises_when_agt_missing() -> None:
    with patch("sap_cloud_sdk.compliance._AGT_AVAILABLE", False):
        with pytest.raises(AGTNotInstalledError):
            create_client(agent_name="agent")


def test_create_client_from_config_type() -> None:
    cfg = ComplianceConfig(agent_name="agent")
    assert cfg.agent_name == "agent"


def test_create_client_with_agent_name_and_policy() -> None:
    client = create_client(
        agent_name="sample-agent",
        policy_file=FIXTURES / "sample.yaml",
        profile_file=FIXTURES / "profile-sample.yaml",
    )
    assert isinstance(client, ComplianceClient)
    assert client.config.agent_name == "sample-agent"
    assert client.middleware is not None
    assert client.profile is not None
    assert client.profile.agent_name == "sample-agent"


def test_create_client_with_explicit_config() -> None:
    cfg = ComplianceConfig(
        agent_name="sample-agent",
        policy_file=FIXTURES / "sample.yaml",
    )
    client = create_client(config=cfg)
    assert client.config is cfg


def test_client_evaluate_and_close() -> None:
    client = create_client(
        agent_name="sample-agent",
        policy_file=FIXTURES / "sample.yaml",
    )
    report = client.evaluate("hello", action="tool:vendor.search")
    assert report.decision.allowed is True
    client.close()


def test_load_profile_requires_configured_path() -> None:
    client = create_client(agent_name="sample-agent")
    with pytest.raises(ValueError):
        client.load_profile()


def test_load_profile_returns_profile() -> None:
    client = create_client(
        agent_name="sample-agent",
        profile_file=FIXTURES / "profile-sample.yaml",
    )
    profile = client.load_profile()
    assert profile.agent_name == "sample-agent"
