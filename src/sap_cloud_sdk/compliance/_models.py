"""Private data models for the compliance module.

These are re-exported through ``sap_cloud_sdk.compliance`` where they form
part of the public API. Kept private so the module layout can evolve without
breaking external imports.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional


def _utcnow() -> datetime:
    """Return timezone-aware UTC ``now``."""
    return datetime.now(timezone.utc)


@dataclass
class AgentProfile:
    """EU AI Act agent attestation profile.

    Mirrors the shape consumed by AGT's ``EUAIActComplianceChecker``. Loaded
    from YAML via :func:`sap_cloud_sdk.compliance.profile.loader.load_profile`.

    Args:
        agent_name: Stable identifier matching :class:`ComplianceConfig`.
        risk_class: One of ``prohibited``, ``high``, ``limited``, ``minimal``.
            High-risk (Annex-III) triggers Article 11/12/15 evidence
            requirements.
        purpose: Free-text intended use description.
        data_categories: Data category tags (e.g. ``personal_data``,
            ``financial``).
        deployer: Legal entity operating the agent.
        provider: Legal entity that developed or supplied the agent.
        annex_iii_area: Optional Annex-III area tag when ``risk_class`` is
            ``high`` (e.g. ``employment``, ``critical_infrastructure``).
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
class PolicyDecision:
    """Outcome of a single policy evaluation.

    Args:
        allowed: ``True`` if the request may proceed.
        rule_id: Identifier of the matched rule (empty when no rule matched).
        reason: Human-readable justification, safe to surface to the caller.
        severity: One of ``info``, ``low``, ``medium``, ``high``, ``critical``.
        evaluated_at: UTC timestamp of the decision.
    """

    allowed: bool
    rule_id: str = ""
    reason: str = ""
    severity: str = "info"
    evaluated_at: datetime = field(default_factory=_utcnow)


@dataclass
class ComplianceReport:
    """Aggregated evaluation result exposed to callers.

    Args:
        decision: Final :class:`PolicyDecision`.
        prompt_injection_score: Score in ``[0, 1]`` when detection ran;
            ``None`` otherwise.
        audit_record_id: Identifier returned by the audit sink when present.
        metadata: Extra evaluator-emitted key/value context.
    """

    decision: PolicyDecision
    prompt_injection_score: Optional[float] = None
    audit_record_id: Optional[str] = None
    metadata: dict[str, Any] = field(default_factory=dict)
