"""Agent profile YAML loader.

Loads the profile shape consumed by :class:`sap_cloud_sdk.compliance.AgentProfile`.
The YAML schema is stable across LoBs; keep the loader forgiving on optional
fields but strict on the identity + risk fields.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Union

import yaml

from sap_cloud_sdk.compliance._models import AgentProfile
from sap_cloud_sdk.compliance.exceptions import (
    PolicyLoadError,
    ProfileValidationError,
)
from sap_cloud_sdk.core.telemetry import Module, Operation, record_metrics

_ALLOWED_RISK_CLASSES = {"prohibited", "high", "limited", "minimal"}


@record_metrics(Module.COMPLIANCE, Operation.COMPLIANCE_PROFILE_LOAD)
def load_profile(path: Union[str, Path]) -> AgentProfile:
    """Load an :class:`AgentProfile` from ``path``.

    Args:
        path: Path to a profile YAML file.

    Returns:
        AgentProfile: Parsed and validated profile.

    Raises:
        PolicyLoadError: If the file cannot be read or parsed.
        ProfileValidationError: If required fields are missing or invalid.
    """
    profile_path = Path(path)
    try:
        raw = yaml.safe_load(profile_path.read_text(encoding="utf-8")) or {}
    except FileNotFoundError as exc:
        raise PolicyLoadError(f"Profile file not found: {profile_path}") from exc
    except OSError as exc:
        raise PolicyLoadError(f"Failed to read {profile_path}: {exc}") from exc
    except yaml.YAMLError as exc:
        raise PolicyLoadError(f"Failed to parse {profile_path}: {exc}") from exc

    return _from_dict(raw, source=str(profile_path))


def _from_dict(data: dict[str, Any], *, source: str) -> AgentProfile:
    agent_name = data.get("id")
    if not agent_name:
        raise ProfileValidationError(f"{source}: profile missing required field 'id'")

    risk_class = str(data.get("risk_class", "minimal")).lower()
    if risk_class not in _ALLOWED_RISK_CLASSES:
        raise ProfileValidationError(
            f"{source}: risk_class must be one of "
            f"{sorted(_ALLOWED_RISK_CLASSES)}, got {risk_class!r}"
        )

    purpose = str(data.get("intended_purpose") or "").strip()
    if not purpose:
        raise ProfileValidationError(
            f"{source}: profile missing required field 'intended_purpose'"
        )

    return AgentProfile(
        agent_name=str(agent_name),
        risk_class=risk_class,
        purpose=purpose,
        data_categories=list(data.get("data_categories") or []),
        deployer=data.get("owner_team"),
        provider=data.get("provider"),
        annex_iii_area=data.get("annex_iii_area"),
        extras={
            k: v
            for k, v in data.items()
            if k
            not in {
                "id",
                "risk_class",
                "intended_purpose",
                "data_categories",
                "owner_team",
                "provider",
                "annex_iii_area",
            }
        },
    )
