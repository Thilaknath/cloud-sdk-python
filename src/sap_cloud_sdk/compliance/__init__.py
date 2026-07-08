"""SAP Cloud SDK for Python — Compliance module.

Optional extra that wraps the Microsoft Agent Governance Toolkit
(``agent-governance-toolkit-core``) with SAP conventions: telemetry
integration, agent profile schema, Annex IV documentation export, and a
Grafana dashboard template. See ``user-guide.md`` for the full walkthrough.

Install::

    pip install sap_cloud_sdk[compliance]

Usage::

    from sap_cloud_sdk.compliance import create_client, ComplianceConfig

    config = ComplianceConfig(
        agent_name="procurement-sourcing",
        policy_file="policies/sourcing.yaml",
        profile_file="policies/profile-sourcing.yaml",
    )
    client = create_client(config=config)
    report = client.evaluate("Find a vendor for widgets", action="tool:vendor.search")
"""

from sap_cloud_sdk.compliance._models import (
    AgentProfile,
    ComplianceReport,
    PolicyDecision,
)
from sap_cloud_sdk.compliance.client import (
    ComplianceClient,
    create_client,
)
from sap_cloud_sdk.compliance.config import ComplianceConfig
from sap_cloud_sdk.compliance.exceptions import (
    AGTNotInstalledError,
    AnnexIVGenerationError,
    ComplianceError,
    PolicyLoadError,
    ProfileValidationError,
)
from sap_cloud_sdk.compliance.middleware import SAPComplianceMiddleware

from importlib.util import find_spec

_AGT_AVAILABLE = find_spec("agentmesh") is not None


__all__ = [
    "create_client",
    "ComplianceClient",
    "ComplianceConfig",
    "SAPComplianceMiddleware",
    "AgentProfile",
    "PolicyDecision",
    "ComplianceReport",
    "ComplianceError",
    "PolicyLoadError",
    "ProfileValidationError",
    "AnnexIVGenerationError",
    "AGTNotInstalledError",
]
