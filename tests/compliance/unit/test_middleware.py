"""Unit tests for SAPComplianceMiddleware."""

from pathlib import Path
from typing import Any

import pytest

from sap_cloud_sdk.compliance import (
    ComplianceConfig,
    ComplianceDecision,
    ComplianceError,
    PolicyLoadError,
    SAPComplianceMiddleware,
)


FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


def _mw(**overrides: Any) -> SAPComplianceMiddleware:
    cfg = ComplianceConfig(
        agent_name=overrides.pop("agent_name", "sample-agent"),
        policy_file=overrides.pop("policy_file", FIXTURES / "sample.yaml"),
        profile_file=overrides.pop("profile_file", None),
        prompt_injection_detection=overrides.pop("prompt_injection_detection", False),
        fail_closed=overrides.pop("fail_closed", True),
    )
    return SAPComplianceMiddleware(cfg)


def test_middleware_allows_benign_prompt() -> None:
    d = _mw().evaluate("hello", action="tool:vendor.search")
    assert isinstance(d, ComplianceDecision)
    assert d.allowed is True


def test_middleware_denies_blocked_vendor() -> None:
    d = _mw().evaluate(
        "order",
        action="tool:vendor.create",
        tool_args={"vendor_id": "vendor-blocked"},
    )
    assert d.allowed is False


def test_middleware_no_policy_returns_allow() -> None:
    cfg = ComplianceConfig(agent_name="agent", policy_file=None)
    mw = SAPComplianceMiddleware(cfg)
    d = mw.evaluate("hello")
    assert d.allowed is True
    assert d.reason == "no policy"


def test_middleware_from_paths_factory() -> None:
    mw = SAPComplianceMiddleware.from_paths(
        agent_name="sample-agent",
        policy_file=FIXTURES / "sample.yaml",
        profile_file=FIXTURES / "profile-sample.yaml",
        prompt_injection_detection=False,
    )
    assert mw.config.agent_name == "sample-agent"
    assert mw.profile is not None
    d = mw.evaluate("hello", action="tool:vendor.search")
    assert d.allowed is True


def test_middleware_load_policy_dir(tmp_path: Path) -> None:
    (tmp_path / "one.yaml").write_text(
        (FIXTURES / "sample.yaml").read_text(encoding="utf-8"), encoding="utf-8"
    )
    mw = _mw(policy_file=None)
    mw.load_policy_dir(tmp_path)
    d = mw.evaluate("hello", action="tool:vendor.search")
    assert d.allowed is True


def test_middleware_load_policy_dir_empty(tmp_path: Path) -> None:
    mw = _mw(policy_file=None)
    with pytest.raises(PolicyLoadError):
        mw.load_policy_dir(tmp_path)


def test_middleware_profile_loaded() -> None:
    mw = _mw(profile_file=FIXTURES / "profile-sample.yaml")
    assert mw.profile is not None
    assert mw.profile.agent_name == "sample-agent"


def test_middleware_fail_closed_on_evaluator_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mw = _mw(fail_closed=True)

    def boom(*_a: object, **_k: object) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(mw._engine, "evaluate", boom)
    d = mw.evaluate("hello", action="tool:vendor.search")
    assert d.allowed is False
    assert d.rule_id == "policy-evaluator"


def test_middleware_fail_open_raises_on_error(monkeypatch: pytest.MonkeyPatch) -> None:
    mw = _mw(fail_closed=False)

    def boom(*_a: object, **_k: object) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(mw._engine, "evaluate", boom)
    with pytest.raises(ComplianceError):
        mw.evaluate("hello", action="tool:vendor.search")


def test_middleware_config_property() -> None:
    mw = _mw()
    assert mw.config.agent_name == "sample-agent"
