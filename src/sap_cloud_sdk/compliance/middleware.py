"""Framework-neutral compliance middleware.

Wraps AGT's ``PolicyEngine`` + ``PromptInjectionDetector`` behind a single
:meth:`evaluate` entry point. Agent frameworks (LangGraph, A2A, custom
handlers) call ``evaluate()`` before every tool call or LLM invocation and
inspect the returned :class:`ComplianceReport` to decide whether to proceed.

The middleware does not decide *how* to respond to a deny — callers wrap
the result in whatever protocol object their framework requires (a
LangChain ``ToolMessage`` with ``status="error"``, an HTTP 403, an A2A
error frame, etc.). This keeps the SDK integration point free of any
framework dependency.
"""

from __future__ import annotations

import time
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
from sap_cloud_sdk.compliance.policies.loader import load_policies, load_policy
from sap_cloud_sdk.compliance.profile.loader import load_profile
from sap_cloud_sdk.core.telemetry import Module, Operation, record_metrics


class SAPComplianceMiddleware:
    """Compliance evaluation for one agent.

    Args:
        config: Validated :class:`ComplianceConfig`.
        tool_to_action: Optional map from tool name to policy action label.
            When a tool name is not in the map, the tool name is used
            verbatim.
        _telemetry_source: Internal telemetry attribution. Not for external
            use.
    """

    def __init__(
        self,
        config: ComplianceConfig,
        *,
        tool_to_action: Optional[dict[str, str]] = None,
        _telemetry_source: Optional[Module] = None,
    ) -> None:
        self._config = config
        self._tool_to_action = tool_to_action or {}
        self._telemetry_source = _telemetry_source
        self._profile: Optional[AgentProfile] = None
        self._engine: Optional[Any] = None
        self._injection_detector: Optional[Any] = None
        self._initialize()

    def _initialize(self) -> None:
        try:
            from agent_os.prompt_injection import (
                DetectionConfig,
                PromptInjectionDetector,
            )
        except ImportError as exc:
            raise AGTNotInstalledError(
                "The compliance extra is not installed. Install with "
                "'pip install sap_cloud_sdk[compliance]'."
            ) from exc

        if self._config.policy_file is not None:
            self._engine = load_policy(self._config.policy_file)

        if self._config.prompt_injection_detection:
            self._injection_detector = PromptInjectionDetector(
                DetectionConfig(sensitivity="balanced")
            )

        if self._config.profile_file is not None:
            self._profile = load_profile(self._config.profile_file)

    @property
    def config(self) -> ComplianceConfig:
        """Return the config bound at construction time."""
        return self._config

    @property
    def profile(self) -> Optional[AgentProfile]:
        """Return the loaded agent profile, if any."""
        return self._profile

    def load_policy_dir(self, directory: Union[str, Path]) -> None:
        """Reload the engine from every ``*.yaml`` in ``directory``.

        Args:
            directory: Directory containing policy YAML files.

        Raises:
            PolicyLoadError: If any file fails to parse.
            AGTNotInstalledError: If the ``compliance`` extra is not installed.
        """
        self._engine = load_policies(directory)

    @record_metrics(Module.COMPLIANCE, Operation.COMPLIANCE_POLICY_EVALUATE)
    def evaluate(
        self,
        prompt: str,
        *,
        action: Optional[str] = None,
        tool_name: Optional[str] = None,
        tool_args: Optional[dict[str, Any]] = None,
        context: Optional[dict[str, Any]] = None,
        stage: str = "pre_tool",
    ) -> ComplianceReport:
        """Evaluate a candidate action against the configured policies.

        Args:
            prompt: Inbound user or tool prompt (used for prompt-injection
                detection).
            action: Explicit policy action label. When omitted, ``tool_name``
                is looked up in ``tool_to_action``.
            tool_name: Optional tool name.
            tool_args: Optional tool-call arguments merged into the
                evaluator context.
            context: Additional context (tenant, user, request id).
            stage: Policy stage (``pre_input``, ``pre_tool``, ``post_tool``,
                ``pre_output``).

        Returns:
            ComplianceReport: Aggregated decision.

        Raises:
            ComplianceError: On evaluator failure when
                ``config.fail_closed=False``.
        """
        resolved_action = action or (
            self._tool_to_action.get(tool_name, tool_name) if tool_name else None
        )

        injection_score: Optional[float] = None
        if self._injection_detector is not None and prompt:
            try:
                result = self._injection_detector.detect(
                    prompt, source=tool_name or "prompt"
                )
                injection_score = getattr(result, "confidence", None)
                if getattr(result, "is_injection", False):
                    return ComplianceReport(
                        decision=PolicyDecision(
                            allowed=False,
                            rule_id="prompt-injection-detector",
                            reason=getattr(result, "explanation", "prompt injection"),
                            severity=self._threat_level(result),
                        ),
                        prompt_injection_score=injection_score,
                    )
            except Exception as exc:
                if self._config.fail_closed:
                    return _fail_closed_report("prompt-injection", exc)
                raise ComplianceError(
                    f"Prompt-injection detection failed: {exc}"
                ) from exc

        if self._engine is None:
            return ComplianceReport(
                decision=PolicyDecision(allowed=True, rule_id="", reason="no policy"),
                prompt_injection_score=injection_score,
            )

        eval_context: dict[str, Any] = {}
        if resolved_action:
            eval_context["action"] = resolved_action
        if tool_args:
            eval_context.update(tool_args)
        if context:
            eval_context.update(context)

        t0 = time.perf_counter()
        try:
            decision = self._engine.evaluate(
                self._config.agent_name, eval_context, stage=stage
            )
        except Exception as exc:
            if self._config.fail_closed:
                return _fail_closed_report("policy-evaluator", exc)
            raise ComplianceError(f"Policy evaluation failed: {exc}") from exc
        latency_ms = (time.perf_counter() - t0) * 1000.0

        return ComplianceReport(
            decision=PolicyDecision(
                allowed=bool(getattr(decision, "allowed", False)),
                rule_id=getattr(decision, "matched_rule", "") or "",
                reason=getattr(decision, "reason", "") or "",
                severity="info",
            ),
            prompt_injection_score=injection_score,
            metadata={"latency_ms": latency_ms},
        )

    @staticmethod
    def _threat_level(result: Any) -> str:
        level = getattr(getattr(result, "threat_level", None), "value", None)
        return str(level) if level else "high"


def _fail_closed_report(source: str, exc: Exception) -> ComplianceReport:
    return ComplianceReport(
        decision=PolicyDecision(
            allowed=False,
            rule_id=source,
            reason=f"fail-closed on {source}: {exc}",
            severity="critical",
        ),
    )
