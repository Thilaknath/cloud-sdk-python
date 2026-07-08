"""Unit tests for :mod:`sap_cloud_sdk.compliance.annex_iv`."""

from pathlib import Path
from unittest.mock import patch

import pytest

from sap_cloud_sdk.compliance.annex_iv.generator import (
    AnnexIVOptions,
    _render_profiles_section,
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


def test_render_profiles_section_with_risk_register() -> None:
    section = _render_profiles_section(
        [
            {
                "id": "sample-agent",
                "risk_class": "high",
                "risk_register": [
                    {
                        "risk": "vendor-blocklist bypass",
                        "likelihood": "low",
                        "severity": "high",
                        "mitigation": "block-vendor-blocklist rule",
                        "residual": "low",
                    }
                ],
                "human_oversight": {"reviewer_role": "procurement-lead"},
                "accuracy_metrics": {"baseline": "0.95 F1"},
            }
        ]
    )
    assert "Risk register" in section
    assert "vendor-blocklist bypass" in section
    assert "Human oversight" in section
    assert "reviewer role" in section
    assert "Accuracy / robustness" in section
    assert "0.95 F1" in section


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
