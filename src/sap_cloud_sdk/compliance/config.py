"""Configuration and validation for SAP Compliance module.

Groups every knob accepted by :class:`ComplianceClient` so that callers can
build a configuration object independently of client instantiation.
"""

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


_AGENT_NAME_PATTERN = re.compile(r"[a-zA-Z0-9._-]+")


def _validate_agent_name(value: str) -> None:
    """Validate agent name characters.

    Raises:
        ValueError: If value contains characters outside ``[a-zA-Z0-9._-]``.
    """
    if not _AGENT_NAME_PATTERN.fullmatch(value):
        raise ValueError(
            f"agent_name must only contain characters from [a-zA-Z0-9._-]. "
            f"Invalid value: {value}"
        )


@dataclass
class ComplianceConfig:
    """Compliance client configuration.

    Args:
        agent_name: Stable identifier for the agent (used in telemetry labels
            and audit records). Validated against ``[a-zA-Z0-9._-]``.
        policy_file: Path to a YAML policy file consumed by AGT's
            ``PolicyEvaluator``. When omitted, the client evaluates against
            defaults only.
        profile_file: Path to the agent profile YAML (risk class, purpose,
            data categories). Required for EU AI Act Annex-III attestation.
        prompt_injection_detection: When ``True``, wraps inbound prompts in
            AGT's ``PromptInjectionDetector`` prior to policy evaluation.
        audit_sink: Reserved for wiring an Audit Log NG client. When ``None``,
            audit records are dropped after evaluation (dev/test only).
        fail_closed: When ``True``, an evaluator exception denies the request;
            when ``False``, exceptions are surfaced to the caller.
    """

    agent_name: str
    policy_file: Optional[Path] = None
    profile_file: Optional[Path] = None
    prompt_injection_detection: bool = True
    audit_sink: Optional[object] = None
    fail_closed: bool = True
    extra_labels: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Validate required fields."""
        if not self.agent_name:
            raise ValueError("agent_name is required")
        _validate_agent_name(self.agent_name)
        if self.policy_file is not None:
            self.policy_file = Path(self.policy_file)
        if self.profile_file is not None:
            self.profile_file = Path(self.profile_file)
