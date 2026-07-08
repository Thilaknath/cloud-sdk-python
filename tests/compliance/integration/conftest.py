"""Shared pytest-bdd fixtures for the compliance integration suite.

Skips every scenario when the ``compliance`` extra is not installed so the
suite is safe to run against the base SDK wheel.
"""

from importlib.util import find_spec
from pathlib import Path

import pytest


FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


@pytest.fixture(autouse=True)
def _skip_without_agt() -> None:
    if find_spec("agentmesh") is None:
        pytest.skip("compliance extra (agent-governance-toolkit-core) not installed")


@pytest.fixture
def policy_file() -> Path:
    return FIXTURES / "sample.yaml"


@pytest.fixture
def profile_file() -> Path:
    return FIXTURES / "profile-sample.yaml"
