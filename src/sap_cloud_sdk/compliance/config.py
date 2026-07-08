"""Configuration and validation for SAP Compliance module.

Groups every knob accepted by :class:`SAPComplianceMiddleware` so that
callers can build a configuration object independently of middleware
instantiation.
"""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Optional


_AGENT_NAME_PATTERN = re.compile(r"[a-zA-Z0-9._-]+")
_ALLOWED_SENSITIVITY = ("low", "balanced", "high")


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
    """Compliance middleware configuration.

    Args:
        agent_name: Stable identifier for the agent (used in telemetry labels
            and audit records). Validated against ``[a-zA-Z0-9._-]``.
        policy_file: Path to a YAML policy file consumed by AGT's
            ``PolicyEvaluator``. When omitted, the middleware evaluates as
            allow-all with a ``reason="no policy"`` decision.
        profile_file: Path to the agent profile YAML (risk class, purpose,
            data categories). Required for EU AI Act Annex-III attestation.
        prompt_injection_detection: When ``True``, wraps inbound prompts in
            AGT's ``PromptInjectionDetector`` prior to policy evaluation.
        injection_sensitivity: Detector sensitivity level — ``low`` /
            ``balanced`` / ``high``. Only used when
            ``prompt_injection_detection=True``.
        fail_closed: When ``True``, an evaluator exception denies the request;
            when ``False``, exceptions are surfaced to the caller.
    """

    agent_name: str
    policy_file: Optional[Path] = None
    profile_file: Optional[Path] = None
    prompt_injection_detection: bool = True
    injection_sensitivity: Literal["low", "balanced", "high"] = "balanced"
    fail_closed: bool = True

    def __post_init__(self) -> None:
        """Validate required fields."""
        if not self.agent_name:
            raise ValueError("agent_name is required")
        _validate_agent_name(self.agent_name)
        if self.injection_sensitivity not in _ALLOWED_SENSITIVITY:
            raise ValueError(
                f"injection_sensitivity must be one of {_ALLOWED_SENSITIVITY}, "
                f"got {self.injection_sensitivity!r}"
            )
        if self.policy_file is not None:
            self.policy_file = Path(self.policy_file)
        if self.profile_file is not None:
            self.profile_file = Path(self.profile_file)
