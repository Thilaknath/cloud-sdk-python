"""Adapter that runs AGT's ``EUAIActRiskClassifier`` against an
:class:`AgentProfile`.

The heavy lifting stays in AGT — this module only translates our profile
shape to AGT's ``AgentRiskProfile`` and forwards the result. Import of
``agentmesh`` is lazy so the base ``sap_cloud_sdk`` install without the
``compliance`` extra keeps working.
"""

from __future__ import annotations

from typing import Any

from sap_cloud_sdk.compliance._models import AgentProfile
from sap_cloud_sdk.compliance.exceptions import AGTNotInstalledError
from sap_cloud_sdk.core.telemetry import Module, Operation, record_metrics


@record_metrics(Module.COMPLIANCE, Operation.COMPLIANCE_EU_AI_ACT_CHECK)
def check(profile: AgentProfile) -> Any:
    """Run AGT's ``EUAIActRiskClassifier`` and return the result.

    Args:
        profile: Loaded :class:`AgentProfile`.

    Returns:
        AGT ``ClassificationResult`` (dataclass with ``risk_level``,
        ``triggers``, ``exemptions_applied``, ``profiling_override``).

    Raises:
        AGTNotInstalledError: If the ``compliance`` extra is not installed.
    """
    try:
        from agentmesh.governance.eu_ai_act import (
            AgentRiskProfile,
            EUAIActRiskClassifier,
        )
    except ImportError as exc:
        raise AGTNotInstalledError(
            "The compliance extra is not installed. Install with "
            "'pip install sap_cloud_sdk[compliance]'."
        ) from exc

    extras = profile.extras
    risk_profile = AgentRiskProfile(
        name=profile.agent_name,
        description=profile.purpose,
        domain=profile.annex_iii_area or "",
        capabilities=list(extras.get("capabilities", []) or []),
        is_safety_component=bool(extras.get("is_safety_component", False)),
        harmonisation_legislation=extras.get("harmonisation_legislation"),
        involves_profiling=bool(extras.get("involves_profiling", False)),
        exemption_tags=list(extras.get("exemption_tags", []) or []),
    )
    return EUAIActRiskClassifier().classify(risk_profile)
