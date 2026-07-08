"""BDD step definitions for the compliance integration feature."""

import json
from pathlib import Path
from typing import Any

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from sap_cloud_sdk.compliance import (
    ComplianceConfig,
    SAPComplianceMiddleware,
)


scenarios("compliance.feature")


@given("the compliance extra is installed")
def _agt_installed() -> None:
    from sap_cloud_sdk.compliance import _AGT_AVAILABLE

    assert _AGT_AVAILABLE, "agent-governance-toolkit-core is required for this suite"


@pytest.fixture
def state() -> dict[str, Any]:
    return {}


@given(
    parsers.parse('a compliance client for agent "{agent_name}"'),
    target_fixture="middleware",
)
def _middleware_default(agent_name: str, policy_file: Path) -> SAPComplianceMiddleware:
    return SAPComplianceMiddleware(
        ComplianceConfig(
            agent_name=agent_name,
            policy_file=policy_file,
            prompt_injection_detection=False,
        )
    )


@given(
    parsers.parse(
        'a compliance client for agent "{agent_name}" with prompt-injection detection enabled'
    ),
    target_fixture="middleware",
)
def _middleware_with_injection(
    agent_name: str, policy_file: Path
) -> SAPComplianceMiddleware:
    return SAPComplianceMiddleware(
        ComplianceConfig(
            agent_name=agent_name,
            policy_file=policy_file,
            prompt_injection_detection=True,
        )
    )


@given("the client uses the fixture policy file")
def _noop(policy_file: Path) -> None:
    assert policy_file.exists()


@when(
    parsers.parse('I evaluate the prompt "{prompt}" with action "{action}"'),
)
def _evaluate_simple(
    middleware: SAPComplianceMiddleware,
    state: dict[str, Any],
    prompt: str,
    action: str,
) -> None:
    state["report"] = middleware.evaluate(prompt, action=action)


@when(
    parsers.parse(
        'I evaluate the prompt "{prompt}" with action "{action}" and tool_args \'{args_json}\''
    ),
)
def _evaluate_with_args(
    middleware: SAPComplianceMiddleware,
    state: dict[str, Any],
    prompt: str,
    action: str,
    args_json: str,
) -> None:
    state["report"] = middleware.evaluate(
        prompt, action=action, tool_args=json.loads(args_json)
    )


@when(parsers.parse('I evaluate the prompt "{prompt}"'))
def _evaluate_prompt_only(
    middleware: SAPComplianceMiddleware,
    state: dict[str, Any],
    prompt: str,
) -> None:
    state["report"] = middleware.evaluate(prompt)


@then("the decision should be allowed")
def _allowed(state: dict[str, Any]) -> None:
    assert state["report"].decision.allowed is True


@then("the decision should be denied")
def _denied(state: dict[str, Any]) -> None:
    assert state["report"].decision.allowed is False


@then("the report should carry no prompt-injection flag")
def _no_injection(state: dict[str, Any]) -> None:
    report = state["report"]
    assert report.decision.rule_id != "prompt-injection-detector"


@then("the report should carry a prompt-injection flag")
def _yes_injection(state: dict[str, Any]) -> None:
    report = state["report"]
    assert report.decision.rule_id == "prompt-injection-detector"


@then("the reason should mention the vendor blocklist")
def _blocked_reason(state: dict[str, Any]) -> None:
    reason = state["report"].decision.reason.lower()
    assert "vendor" in reason or "block" in reason
