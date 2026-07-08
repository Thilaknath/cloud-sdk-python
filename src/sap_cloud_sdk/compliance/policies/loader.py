"""Policy YAML loader.

Thin wrapper around AGT's ``PolicyEngine``. Callers get back a ready
engine already populated with one or many policies. Kept intentionally
minimal — SDK does not own policy semantics; AGT does.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Union

from sap_cloud_sdk.compliance.exceptions import (
    AGTNotInstalledError,
    PolicyLoadError,
)


def _import_engine() -> Any:
    try:
        from agentmesh.governance import PolicyEngine
    except ImportError as exc:
        raise AGTNotInstalledError(
            "The compliance extra is not installed. Install with "
            "'pip install sap_cloud_sdk[compliance]'."
        ) from exc
    return PolicyEngine


def load_policy(path: Union[str, Path]) -> Any:
    """Load a single YAML policy file into a fresh ``PolicyEngine``.

    Args:
        path: Path to the policy YAML.

    Returns:
        A populated ``agentmesh.governance.PolicyEngine`` instance.

    Raises:
        PolicyLoadError: If the file cannot be parsed.
        AGTNotInstalledError: If the ``compliance`` extra is not installed.
    """
    PolicyEngine = _import_engine()
    engine = PolicyEngine()
    policy_path = Path(path)
    if not policy_path.exists():
        raise PolicyLoadError(f"Policy file not found: {policy_path}")
    try:
        engine.load_yaml_file(str(policy_path))
    except Exception as exc:
        raise PolicyLoadError(f"Failed to parse {policy_path}: {exc}") from exc
    return engine


def load_policies(directory: Union[str, Path]) -> Any:
    """Load every ``*.yaml`` under ``directory`` (except ``profile-*.yaml``).

    Args:
        directory: Directory containing policy YAML files.

    Returns:
        A ``PolicyEngine`` populated with all discovered policies.

    Raises:
        PolicyLoadError: If no files are found or any file fails to parse.
        AGTNotInstalledError: If the ``compliance`` extra is not installed.
    """
    PolicyEngine = _import_engine()
    engine = PolicyEngine()
    base = Path(directory)
    files = sorted(p for p in base.glob("*.yaml") if not p.name.startswith("profile-"))
    if not files:
        raise PolicyLoadError(f"No policy YAML files found in {base}")
    for f in files:
        try:
            engine.load_yaml_file(str(f))
        except Exception as exc:
            raise PolicyLoadError(f"Failed to parse {f}: {exc}") from exc
    return engine


def load_policy_objects(directory: Union[str, Path]) -> list[Any]:
    """Load every ``*.yaml`` under ``directory`` as raw ``Policy`` objects.

    Used by the Annex IV generator which requires ``list[Policy]`` rather
    than an engine.

    Args:
        directory: Directory containing policy YAML files.

    Returns:
        List of ``agentmesh.governance.Policy`` objects.

    Raises:
        AGTNotInstalledError: If the ``compliance`` extra is not installed.
        PolicyLoadError: If any file fails to parse.
    """
    try:
        from agentmesh.governance import Policy
    except ImportError as exc:
        raise AGTNotInstalledError(
            "The compliance extra is not installed. Install with "
            "'pip install sap_cloud_sdk[compliance]'."
        ) from exc

    base = Path(directory)
    files = sorted(p for p in base.glob("*.yaml") if not p.name.startswith("profile-"))
    policies: list[Any] = []
    for f in files:
        try:
            policies.append(Policy.from_yaml_file(str(f)))
        except Exception as exc:
            raise PolicyLoadError(f"Failed to parse {f}: {exc}") from exc
    return policies
