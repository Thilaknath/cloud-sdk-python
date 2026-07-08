"""Private data models for the compliance module.

These are re-exported through ``sap_cloud_sdk.compliance`` where they form
part of the public API. Kept private so the module layout can evolve without
breaking external imports.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional


def _utcnow() -> datetime:
    """Return timezone-aware UTC ``now``."""
    return datetime.now(timezone.utc)


class Stage(str, Enum):
    """Policy evaluation lifecycle stages.

    ``str`` subclass so existing string call sites (``stage="pre_tool"``)
    keep working while typed callers can use ``Stage.PRE_TOOL``.
    """

    PRE_INPUT = "pre_input"
    PRE_TOOL = "pre_tool"
    POST_TOOL = "post_tool"
    PRE_OUTPUT = "pre_output"


@dataclass
class AgentProfile:
    """EU AI Act agent attestation profile.

    Loaded from YAML via
    :func:`sap_cloud_sdk.compliance.profile.loader.load_profile`.
    """

    agent_name: str
    risk_class: str
    purpose: str
    data_categories: list[str] = field(default_factory=list)
    deployer: Optional[str] = None
    provider: Optional[str] = None
    annex_iii_area: Optional[str] = None
    extras: dict[str, Any] = field(default_factory=dict)


@dataclass
class ComplianceDecision:
    """Result of a compliance evaluation.

    Args:
        allowed: ``True`` if the request may proceed.
        rule_id: Identifier of the matched rule (empty when no rule matched).
        reason: Human-readable justification, safe to surface to the caller.
        severity: One of ``info``, ``low``, ``medium``, ``high``, ``critical``.
        action: AGT policy action verb: ``allow``, ``deny``, ``warn``,
            ``require_approval``, ``log``. Empty when no policy engine ran or
            the decision came from the prompt-injection detector.
        prompt_injection_score: Score in ``[0, 1]`` when detection ran;
            ``None`` otherwise.
        latency_ms: Policy evaluation latency in milliseconds (``None`` when
            no policy engine ran).
        evaluated_at: UTC timestamp of the decision.
    """

    allowed: bool
    rule_id: str = ""
    reason: str = ""
    severity: str = "info"
    action: str = ""
    prompt_injection_score: Optional[float] = None
    latency_ms: Optional[float] = None
    evaluated_at: datetime = field(default_factory=_utcnow)
