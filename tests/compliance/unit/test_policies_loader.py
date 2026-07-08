"""Unit tests for the policy loader."""

from pathlib import Path

import pytest

from sap_cloud_sdk.compliance.exceptions import PolicyLoadError
from sap_cloud_sdk.compliance.policies.loader import (
    load_engine,
    load_policy_objects,
)


FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


def test_load_engine_from_file() -> None:
    engine = load_engine(FIXTURES / "sample.yaml")
    assert engine is not None
    assert engine.list_policies()


def test_load_engine_missing(tmp_path: Path) -> None:
    with pytest.raises(PolicyLoadError):
        load_engine(tmp_path / "missing.yaml")


def test_load_engine_bad_yaml(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text(": : : not yaml", encoding="utf-8")
    with pytest.raises(PolicyLoadError):
        load_engine(bad)


def test_load_engine_from_directory() -> None:
    engine = load_engine(FIXTURES)
    assert engine.list_policies()


def test_load_engine_empty_directory(tmp_path: Path) -> None:
    with pytest.raises(PolicyLoadError):
        load_engine(tmp_path)


def test_load_policy_objects_from_directory() -> None:
    policies = load_policy_objects(FIXTURES)
    assert len(policies) >= 1
    assert all(hasattr(p, "rules") for p in policies)


def test_load_policy_objects_from_file() -> None:
    policies = load_policy_objects(FIXTURES / "sample.yaml")
    assert len(policies) == 1


def test_load_engine_skips_profile_files(tmp_path: Path) -> None:
    (tmp_path / "profile-x.yaml").write_text("id: x\n", encoding="utf-8")
    with pytest.raises(PolicyLoadError):
        load_engine(tmp_path)
