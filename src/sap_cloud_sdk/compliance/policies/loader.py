"""Policy YAML loader.

One code path from YAML to AGT policy objects. ``load_engine`` composes it
into a populated ``PolicyEngine``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Union

import yaml

from sap_cloud_sdk.compliance.exceptions import (
    AGTNotInstalledError,
    PolicyLoadError,
)


def _import_agt() -> tuple[Any, Any]:
    try:
        from agentmesh.governance import Policy, PolicyEngine
    except ImportError as exc:
        raise AGTNotInstalledError(
            "The compliance extra is not installed. Install with "
            "'pip install sap_cloud_sdk[compliance]'."
        ) from exc
    return Policy, PolicyEngine


def _yaml_files(source: Path) -> list[Path]:
    if source.is_dir():
        files = sorted(
            p for p in source.glob("*.yaml") if not p.name.startswith("profile-")
        )
        if not files:
            raise PolicyLoadError(f"No policy YAML files found in {source}")
        return files
    if source.is_file():
        return [source]
    raise PolicyLoadError(f"Policy source not found: {source}")


def load_policy_objects(source: Union[str, Path]) -> list[Any]:
    """Load ``Policy`` objects from a file or directory.

    Args:
        source: Either a single ``.yaml`` file or a directory. Directories
            are scanned for ``*.yaml`` excluding ``profile-*.yaml``.

    Returns:
        List of ``agentmesh.governance.Policy`` objects.

    Raises:
        AGTNotInstalledError: If the ``compliance`` extra is not installed.
        PolicyLoadError: If any file fails to parse.
    """
    from pydantic import ValidationError

    Policy, _ = _import_agt()
    policies: list[Any] = []
    for f in _yaml_files(Path(source)):
        try:
            policies.append(Policy.from_yaml_file(str(f)))
        except (yaml.YAMLError, ValidationError, OSError) as exc:
            raise PolicyLoadError(f"Failed to parse {f}: {exc}") from exc
    return policies


def load_engine(source: Union[str, Path]) -> Any:
    """Load policies and return a ready ``PolicyEngine``.

    Composes :func:`load_policy_objects` + ``PolicyEngine.load_policy``.

    Args:
        source: File or directory as accepted by :func:`load_policy_objects`.

    Returns:
        A populated ``agentmesh.governance.PolicyEngine`` instance.

    Raises:
        AGTNotInstalledError: If the ``compliance`` extra is not installed.
        PolicyLoadError: If any file fails to parse.
    """
    _, PolicyEngine = _import_agt()
    engine = PolicyEngine()
    for policy in load_policy_objects(source):
        engine.load_policy(policy)
    return engine
