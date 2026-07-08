"""Unit tests for the policy loader."""

from pathlib import Path

import pytest

from sap_cloud_sdk.compliance.exceptions import PolicyLoadError
from sap_cloud_sdk.compliance.policies.loader import (
    load_policies,
    load_policy,
    load_policy_objects,
)


FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


def test_load_policy_returns_engine() -> None:
    engine = load_policy(FIXTURES / "sample.yaml")
    assert engine is not None
    assert engine.list_policies()


def test_load_policy_missing_file(tmp_path: Path) -> None:
    with pytest.raises(PolicyLoadError):
        load_policy(tmp_path / "missing.yaml")


def test_load_policy_bad_yaml(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text(": : : not yaml", encoding="utf-8")
    with pytest.raises(PolicyLoadError):
        load_policy(bad)


def test_load_policies_returns_engine() -> None:
    engine = load_policies(FIXTURES)
    assert engine.list_policies()


def test_load_policies_empty_directory(tmp_path: Path) -> None:
    with pytest.raises(PolicyLoadError):
        load_policies(tmp_path)


def test_load_policy_objects_returns_list() -> None:
    policies = load_policy_objects(FIXTURES)
    assert len(policies) >= 1
    assert all(hasattr(p, "rules") for p in policies)


def test_load_policies_skips_profile_files(tmp_path: Path) -> None:
    # Only profile-*.yaml files present → no policies discovered.
    (tmp_path / "profile-x.yaml").write_text("id: x\n", encoding="utf-8")
    with pytest.raises(PolicyLoadError):
        load_policies(tmp_path)
