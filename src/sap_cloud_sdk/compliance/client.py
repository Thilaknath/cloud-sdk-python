"""ComplianceClient — high-level entry point.

Wraps :class:`SAPComplianceMiddleware` and the profile loader behind a
single client, mirroring the shape of
:class:`sap_cloud_sdk.core.auditlog_ng.AuditClient`. Records metrics through
the SDK's telemetry pipeline.
"""

from pathlib import Path
from typing import Any, Optional, Union

from sap_cloud_sdk.compliance._models import (
    AgentProfile,
    ComplianceReport,
    PolicyDecision,
)
from sap_cloud_sdk.compliance.config import ComplianceConfig
from sap_cloud_sdk.compliance.exceptions import (
    AGTNotInstalledError,
    ComplianceError,
)
from sap_cloud_sdk.compliance.middleware import SAPComplianceMiddleware
from sap_cloud_sdk.compliance.profile.loader import load_profile
from sap_cloud_sdk.core.telemetry import Module, Operation, record_metrics


class ComplianceClient:
    """Entry point for policy evaluation, profile handling and Annex IV export.

    Instances are cheap to construct but should be cached per agent to avoid
    re-parsing policy files.

    Args:
        config: Validated :class:`ComplianceConfig`.
        tool_to_action: Optional map from tool name to policy action label,
            forwarded to :class:`SAPComplianceMiddleware`.
        _telemetry_source: Internal parameter. Set by callers within the SDK
            to attribute metrics to the calling module. Not for external use.
    """

    def __init__(
        self,
        config: ComplianceConfig,
        *,
        tool_to_action: Optional[dict[str, str]] = None,
        _telemetry_source: Optional[Module] = None,
    ) -> None:
        self._config = config
        self._telemetry_source = _telemetry_source
        self._middleware = SAPComplianceMiddleware(
            config,
            tool_to_action=tool_to_action,
            _telemetry_source=_telemetry_source,
        )

    @property
    def config(self) -> ComplianceConfig:
        """Return the config bound at construction time."""
        return self._config

    @property
    def middleware(self) -> SAPComplianceMiddleware:
        """Return the underlying middleware for framework integration."""
        return self._middleware

    @property
    def profile(self) -> Optional[AgentProfile]:
        """Return the loaded :class:`AgentProfile` (``None`` if not loaded)."""
        return self._middleware.profile

    def evaluate(
        self,
        prompt: str,
        *,
        action: Optional[str] = None,
        tool_name: Optional[str] = None,
        tool_args: Optional[dict[str, Any]] = None,
        context: Optional[dict[str, Any]] = None,
    ) -> ComplianceReport:
        """Evaluate ``prompt`` against configured policies.

        Args:
            prompt: Inbound user or tool prompt.
            action: Optional action label (e.g. ``tool:vendor.create``).
            tool_name: Optional tool name (falls back to
                ``tool_to_action`` map).
            tool_args: Optional tool-call arguments merged into evaluator
                context.
            context: Optional evaluator context (tenant, user, request id).

        Returns:
            ComplianceReport: Aggregated decision and telemetry metadata.

        Raises:
            AGTNotInstalledError: If the ``compliance`` extra is not
                installed.
            ComplianceError: On evaluator failure when ``fail_closed=False``.
        """
        return self._middleware.evaluate(
            prompt,
            action=action,
            tool_name=tool_name,
            tool_args=tool_args,
            context=context,
        )

    @record_metrics(Module.COMPLIANCE, Operation.COMPLIANCE_PROFILE_LOAD)
    def load_profile(self) -> AgentProfile:
        """Load and return the agent profile from ``config.profile_file``.

        Raises:
            PolicyLoadError: If the file cannot be read.
            ProfileValidationError: If the profile fails schema validation.
            ValueError: If ``config.profile_file`` is not set.
        """
        if self._config.profile_file is None:
            raise ValueError("profile_file is not configured on this ComplianceConfig")
        profile = load_profile(self._config.profile_file)
        self._middleware._profile = profile
        return profile

    def close(self) -> None:
        """Release evaluator resources."""
        self._middleware._engine = None


def create_client(
    *,
    config: Optional[ComplianceConfig] = None,
    agent_name: Optional[str] = None,
    policy_file: Optional[Union[str, Path]] = None,
    profile_file: Optional[Union[str, Path]] = None,
    tool_to_action: Optional[dict[str, str]] = None,
    _telemetry_source: Optional[Module] = None,
) -> ComplianceClient:
    """Create a :class:`ComplianceClient`.

    Two mutually exclusive ways to provide configuration:

    1. **Explicit config object** — pass a pre-built :class:`ComplianceConfig`
       via ``config``; other keyword arguments (except ``tool_to_action``)
       are ignored.
    2. **Explicit keyword arguments** — pass ``agent_name`` and optionally
       ``policy_file`` / ``profile_file``.

    Args:
        config: Optional pre-built config.
        agent_name: Agent identifier (required when ``config`` is not given).
        policy_file: Path to policy YAML.
        profile_file: Path to agent profile YAML.
        tool_to_action: Optional tool-name → policy-action label map.
        _telemetry_source: Internal telemetry attribution. Not for external
            use.

    Returns:
        ComplianceClient: Ready-to-use client.

    Raises:
        ValueError: If neither ``config`` nor ``agent_name`` is provided.
        AGTNotInstalledError: If the ``compliance`` extra is not installed.
    """
    if config is None:
        if not agent_name:
            raise ValueError("agent_name is required when config is not provided")
        config = ComplianceConfig(
            agent_name=agent_name,
            policy_file=Path(policy_file) if policy_file else None,
            profile_file=Path(profile_file) if profile_file else None,
        )
    from sap_cloud_sdk.compliance import _AGT_AVAILABLE

    if not _AGT_AVAILABLE:
        raise AGTNotInstalledError(
            "The compliance extra is not installed. Install with "
            "'pip install sap_cloud_sdk[compliance]'."
        )
    try:
        return ComplianceClient(
            config,
            tool_to_action=tool_to_action,
            _telemetry_source=_telemetry_source,
        )
    except AGTNotInstalledError:
        raise
    except Exception as e:
        raise ComplianceError(f"Failed to create compliance client: {e}") from e


__all__ = [
    "ComplianceClient",
    "create_client",
    "PolicyDecision",
    "ComplianceReport",
    "AgentProfile",
]
