"""Unit tests for :mod:`sap_cloud_sdk.compliance.annex_iv`."""

from pathlib import Path
from unittest.mock import patch

import pytest

from sap_cloud_sdk.compliance.annex_iv.generator import (
    AnnexIVOptions,
    _render_profiles_section,
    git_short_sha,
    regenerate,
)
from sap_cloud_sdk.compliance.exceptions import AGTNotInstalledError


def test_render_profiles_section_empty() -> None:
    assert _render_profiles_section([]) == ""


def test_render_profiles_section_basic() -> None:
    section = _render_profiles_section(
        [
            {
                "id": "sample-agent",
                "display_name": "Sample Agent",
                "owner_team": "platform",
                "owner_email": "platform@example.com",
                "version": "1.0.0",
                "deployed_at": "2026-01-01",
                "risk_class": "high",
                "autonomy_level": "supervised",
                "eu_ai_act": {"has_human_oversight": True},
            }
        ]
    )
    assert "Sample Agent" in section
    assert "risk class" in section
    assert "has_human_oversight=True" in section


def test_git_short_sha_returns_string(tmp_path: Path) -> None:
    result = git_short_sha(tmp_path)
    assert isinstance(result, str)


def test_regenerate_raises_when_agt_missing(tmp_path: Path) -> None:
    with patch(
        "sap_cloud_sdk.compliance.annex_iv.generator.load_policy_objects",
        side_effect=AGTNotInstalledError("no agt"),
    ):
        with pytest.raises(AGTNotInstalledError):
            regenerate(
                tmp_path,
                options=AnnexIVOptions(
                    system_name="test",
                    provider="test",
                    system_description="test",
                ),
            )
