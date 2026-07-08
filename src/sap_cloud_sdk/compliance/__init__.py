"""SAP Cloud SDK for Python — Compliance module.

Optional extra that wraps the Microsoft Agent Governance Toolkit
(``agent-governance-toolkit-core``) with SAP conventions: telemetry
integration, agent profile schema, Annex IV documentation export, and a
Grafana dashboard template. See ``user-guide.md`` for the full walkthrough.

Install::

    pip install sap_cloud_sdk[compliance]

Usage::

    from sap_cloud_sdk.compliance import SAPComplianceMiddleware

    middleware = SAPComplianceMiddleware.from_paths(
        agent_name="procurement-sourcing",
        policy_file="policies/sourcing.yaml",
        profile_file="policies/profile-sourcing.yaml",
    )
    decision = middleware.evaluate(
        "Find a vendor for widgets",
        action="tool:vendor.search",
    )
"""

from sap_cloud_sdk.compliance._models import AgentProfile, ComplianceDecision, Stage
from sap_cloud_sdk.compliance.config import ComplianceConfig
from sap_cloud_sdk.compliance.exceptions import (
    AGTNotInstalledError,
    AnnexIVGenerationError,
    ComplianceError,
    PolicyLoadError,
    ProfileValidationError,
)
from sap_cloud_sdk.compliance.middleware import SAPComplianceMiddleware


__all__ = [
    "ComplianceConfig",
    "SAPComplianceMiddleware",
    "AgentProfile",
    "ComplianceDecision",
    "Stage",
    "ComplianceError",
    "PolicyLoadError",
    "ProfileValidationError",
    "AnnexIVGenerationError",
    "AGTNotInstalledError",
]
