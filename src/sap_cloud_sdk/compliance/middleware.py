"""Framework-neutral compliance middleware.

Wraps AGT's ``PolicyEngine`` + ``PromptInjectionDetector`` behind a single
:meth:`evaluate` entry point. Agent frameworks (LangGraph, A2A, custom
handlers) call ``evaluate()`` before every tool call or LLM invocation and
inspect the returned :class:`ComplianceDecision` to decide whether to
proceed.

The middleware does not decide *how* to respond to a deny — callers wrap
the result in whatever protocol object their framework requires (a
LangChain ``ToolMessage`` with ``status="error"``, an HTTP 403, an A2A
error frame, etc.). This keeps the SDK integration point free of any
framework dependency.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Literal, Optional, Union, cast

from sap_cloud_sdk.compliance._models import AgentProfile, ComplianceDecision
from sap_cloud_sdk.compliance.config import ComplianceConfig
from sap_cloud_sdk.compliance.exceptions import (
    AGTNotInstalledError,
    ComplianceError,
)
from sap_cloud_sdk.compliance.policies.loader import load_engine
from sap_cloud_sdk.compliance.profile.loader import load_profile
from sap_cloud_sdk.core.telemetry import Module, Operation, record_metrics
from sap_cloud_sdk.core.telemetry.tracer import add_span_attribute


class SAPComplianceMiddleware:
    """Compliance evaluation for one agent.

    Args:
        config: Validated :class:`ComplianceConfig`.
    """

    def __init__(self, config: ComplianceConfig) -> None:
        self._config = config
        self._profile: Optional[AgentProfile] = None
        self._engine: Optional[Any] = None
        self._injection_detector: Optional[Any] = None
        self._initialize()

    @classmethod
    def from_paths(
        cls,
        *,
        agent_name: str,
        policy_file: Optional[Union[str, Path]] = None,
        profile_file: Optional[Union[str, Path]] = None,
        prompt_injection_detection: bool = True,
        injection_sensitivity: str = "balanced",
        fail_closed: bool = True,
    ) -> "SAPComplianceMiddleware":
        """Construct a middleware from explicit paths without a config object."""
        config = ComplianceConfig(
            agent_name=agent_name,
            policy_file=Path(policy_file) if policy_file else None,
            profile_file=Path(profile_file) if profile_file else None,
            prompt_injection_detection=prompt_injection_detection,
            injection_sensitivity=cast(
                'Literal["low", "balanced", "high"]', injection_sensitivity
            ),
            fail_closed=fail_closed,
        )
        return cls(config)

    def _initialize(self) -> None:
        if self._config.policy_file is not None:
            self._engine = load_engine(self._config.policy_file)

        if self._config.prompt_injection_detection:
            try:
                from agent_os.prompt_injection import (
                    DetectionConfig,
                    PromptInjectionDetector,
                )
            except ImportError as exc:
                raise AGTNotInstalledError(
                    "Prompt-injection detection requires the compliance "
                    "extra. Install with 'pip install "
                    "sap_cloud_sdk[compliance]' or set "
                    "prompt_injection_detection=False."
                ) from exc
            self._injection_detector = PromptInjectionDetector(
                DetectionConfig(sensitivity=self._config.injection_sensitivity)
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
        self._engine = load_engine(directory)

    @record_metrics(Module.COMPLIANCE, Operation.COMPLIANCE_POLICY_EVALUATE)
    def evaluate(
        self,
        prompt: str,
        *,
        action: Optional[str] = None,
        tool_args: Optional[dict[str, Any]] = None,
        context: Optional[dict[str, Any]] = None,
        stage: str = "pre_tool",
    ) -> ComplianceDecision:
        """Evaluate a candidate action against the configured policies.

        Args:
            prompt: Inbound user or tool prompt (used for prompt-injection
                detection).
            action: Explicit policy action label.
            tool_args: Optional tool-call arguments merged into the evaluator
                context.
            context: Additional context (tenant, user, request id).
            stage: Policy stage (``pre_input``, ``pre_tool``, ``post_tool``,
                ``pre_output``).

        Returns:
            ComplianceDecision: The evaluation result.

        Raises:
            ComplianceError: On evaluator failure when
                ``config.fail_closed=False``.
        """
        injection_decision, injection_score = self._detect_injection(prompt)
        if injection_decision is not None:
            _emit_decision_attrs(injection_decision, stage=stage)
            return injection_decision

        if self._engine is None:
            decision = ComplianceDecision(
                allowed=True,
                rule_id="",
                reason="no policy",
                prompt_injection_score=injection_score,
            )
            _emit_decision_attrs(decision, stage=stage)
            return decision

        eval_context = self._build_context(action, tool_args, context)
        decision = self._evaluate_policy(eval_context, stage, injection_score)
        _emit_decision_attrs(decision, stage=stage)
        return decision

    def _detect_injection(
        self, prompt: str
    ) -> tuple[Optional[ComplianceDecision], Optional[float]]:
        """Run prompt-injection detection.

        Returns:
            A tuple ``(decision, score)``. ``decision`` is non-None only when
            an injection was detected (or fail-closed on detector error);
            ``score`` is the confidence value from the detector, or ``None``
            when detection did not run.
        """
        if self._injection_detector is None or not prompt:
            return None, None

        try:
            result = self._injection_detector.detect(prompt, source="prompt")
        except (RuntimeError, ValueError) as exc:
            if self._config.fail_closed:
                return _fail_closed("prompt-injection", exc), None
            raise ComplianceError(f"Prompt-injection detection failed: {exc}") from exc

        score = getattr(result, "confidence", None)
        if not getattr(result, "is_injection", False):
            return None, score

        level = getattr(getattr(result, "threat_level", None), "value", None)
        decision = ComplianceDecision(
            allowed=False,
            rule_id="prompt-injection-detector",
            reason=getattr(result, "explanation", "prompt injection"),
            severity=str(level) if level else "high",
            prompt_injection_score=score,
        )
        return decision, score

    @staticmethod
    def _build_context(
        action: Optional[str],
        tool_args: Optional[dict[str, Any]],
        context: Optional[dict[str, Any]],
    ) -> dict[str, Any]:
        eval_context: dict[str, Any] = {}
        if action:
            eval_context["action"] = action
        if tool_args:
            eval_context.update(tool_args)
        if context:
            eval_context.update(context)
        return eval_context

    def _evaluate_policy(
        self,
        eval_context: dict[str, Any],
        stage: str,
        injection_score: Optional[float],
    ) -> ComplianceDecision:
        assert self._engine is not None
        t0 = time.perf_counter()
        try:
            decision = self._engine.evaluate(
                self._config.agent_name, eval_context, stage=stage
            )
        except (RuntimeError, ValueError, KeyError) as exc:
            if self._config.fail_closed:
                return _fail_closed("policy-evaluator", exc)
            raise ComplianceError(f"Policy evaluation failed: {exc}") from exc
        latency_ms = (time.perf_counter() - t0) * 1000.0

        action = str(getattr(decision, "action", "") or "")
        return ComplianceDecision(
            allowed=bool(getattr(decision, "allowed", False)),
            rule_id=getattr(decision, "matched_rule", "") or "",
            reason=getattr(decision, "reason", "") or "",
            severity=_severity_from_action(action),
            action=action,
            prompt_injection_score=injection_score,
            latency_ms=latency_ms,
        )


def _fail_closed(source: str, exc: Exception) -> ComplianceDecision:
    return ComplianceDecision(
        allowed=False,
        rule_id=source,
        reason=f"fail-closed on {source}: {exc}",
        severity="critical",
    )


_ACTION_SEVERITY = {
    "allow": "info",
    "log": "info",
    "warn": "warn",
    "require_approval": "warn",
    "deny": "high",
}


def _severity_from_action(action: str) -> str:
    """Map an AGT policy action verb to a severity label.

    Unknown or empty actions fall back to ``info`` so the field always carries
    a legal value even if AGT introduces a new action verb.
    """
    return _ACTION_SEVERITY.get(action, "info")


def _emit_decision_attrs(decision: ComplianceDecision, *, stage: str) -> None:
    add_span_attribute("compliance.stage", stage)
    add_span_attribute("compliance.allowed", decision.allowed)
    if decision.rule_id:
        add_span_attribute("compliance.rule_id", decision.rule_id)
    if decision.severity:
        add_span_attribute("compliance.severity", decision.severity)
    if decision.action:
        add_span_attribute("compliance.action", decision.action)
    if decision.prompt_injection_score is not None:
        add_span_attribute(
            "compliance.prompt_injection_score", decision.prompt_injection_score
        )
