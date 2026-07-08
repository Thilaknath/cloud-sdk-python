# Compliance module — user guide

Opt-in wrapper around the Microsoft Agent Governance Toolkit
(`agent-governance-toolkit-core`) that gives SAP agent teams a single
integration point for EU AI Act evidence: policy evaluation, prompt-injection
detection, agent profile attestation, Annex IV documentation export, and a
Grafana dashboard template.

## Overview

The module is a thin facade. It does not re-implement governance logic —
it wraps AGT primitives with SAP conventions:

- SDK-native telemetry via `@record_metrics` (`Module.COMPLIANCE`).
- Config dataclass shape matching other SDK modules (e.g. `auditlog_ng`).
- Reusable GitHub Actions workflow for Annex IV drift detection.
- Grafana dashboard template with `${DS_PROMETHEUS}` placeholders.

## Install

```bash
pip install "sap_cloud_sdk[compliance]"
```

Installs `agent-governance-toolkit-core>=4.0.0` from PyPI. Base
`pip install sap_cloud_sdk` remains AGT-free.

Importing `sap_cloud_sdk.compliance` without the extra succeeds; AGT is
loaded lazily. Constructing `SAPComplianceMiddleware` with
`prompt_injection_detection=True` or evaluating against a policy file
without the extra installed raises `AGTNotInstalledError` with an
actionable message.

## Quick start

```python
from sap_cloud_sdk.compliance import SAPComplianceMiddleware

middleware = SAPComplianceMiddleware.from_paths(
    agent_name="procurement-sourcing",
    policy_file="policies/sourcing.yaml",
    profile_file="policies/profile-sourcing.yaml",
    prompt_injection_detection=True,
    fail_closed=True,
)

decision = middleware.evaluate(
    prompt="Find a vendor for widgets",
    action="tool:vendor.search",
    context={"tenant": "acme"},
)
if not decision.allowed:
    raise PermissionError(decision.reason)
```

`decision` is a flat `ComplianceDecision` — access `.allowed`, `.rule_id`,
`.reason`, `.severity`, `.action`, `.prompt_injection_score`,
`.latency_ms` directly. `.action` carries AGT's raw policy verb
(`allow`, `deny`, `warn`, `require_approval`, `log`) — empty when the
decision came from the prompt-injection detector or the no-policy path.
`.severity` is derived from `.action` (`deny` → `high`,
`warn`/`require_approval` → `warn`, `allow`/`log` → `info`).

## Configuration

`ComplianceConfig` fields:

| Field | Purpose |
|---|---|
| `agent_name` | Stable identifier; appears in telemetry and audit records. |
| `policy_file` | YAML file (or directory) consumed by AGT's `PolicyEngine`. |
| `profile_file` | Agent profile YAML — risk class, purpose, data categories. |
| `prompt_injection_detection` | Enable AGT's prompt-injection detector. |
| `injection_sensitivity` | Detector sensitivity — `low` \| `balanced` \| `high`. Default `balanced`. |
| `fail_closed` | Deny on evaluator exception (default `True`). |

`SAPComplianceMiddleware.from_paths(...)` is the sugar factory. Instantiate
`SAPComplianceMiddleware(config)` directly if you already have a
`ComplianceConfig`.

## API reference

Public re-exports from `sap_cloud_sdk.compliance`:

- `SAPComplianceMiddleware` — evaluation entry point.
- `ComplianceConfig` — configuration dataclass.
- `AgentProfile` — profile dataclass.
- `ComplianceDecision` — flat result type.
- `Stage` — typed lifecycle enum (`PRE_INPUT`, `PRE_TOOL`, `POST_TOOL`,
  `PRE_OUTPUT`). `str` subclass — passing `stage="pre_tool"` or
  `stage=Stage.PRE_TOOL` both work.
- Exceptions: `ComplianceError`, `PolicyLoadError`, `ProfileValidationError`,
  `AnnexIVGenerationError`, `AGTNotInstalledError`.

## Common scenarios

### Annex IV documentation

```bash
python -m sap_cloud_sdk.compliance.annex_iv /path/to/agent-repo \
  --system-name "procurement-sourcing" \
  --provider "example.com" \
  --description "Sourcing agent."
```

Emits a Markdown file suitable for the EU AI Act Article 11 technical
documentation obligation. Deterministic across runs (safe for CI drift
gates). Reads `policies/*.yaml` for rules and `policies/profile-*.yaml`
for the appendix — including `risk_register`, `human_oversight`, and
`accuracy_metrics` tables.

Wire into CI via the reusable workflow:

```yaml
jobs:
  annex-iv:
    uses: SAP/cloud-sdk-python/.github/workflows/annex-iv-reusable.yml@main
    with:
      repo-root: .
```

### EU AI Act risk classification

```python
from sap_cloud_sdk.compliance.profile.eu_ai_act import check
from sap_cloud_sdk.compliance.profile.loader import load_profile

profile = load_profile("policies/profile-sourcing.yaml")
result = check(profile)
print(result.risk_level, result.triggers)
```

Wraps AGT's `EUAIActRiskClassifier`.

### Policy stages

`evaluate()` accepts `stage=` — either a string literal (`"pre_input"`,
`"pre_tool"`, `"post_tool"`, `"pre_output"`) or the typed `Stage` enum.
Rules filter by matching `stage`. Default is `"pre_tool"`.

```python
from sap_cloud_sdk.compliance import Stage

decision = middleware.evaluate(
    prompt="Approve PO",
    action="tool:po.create",
    stage=Stage.POST_TOOL,
)
```

### Grafana dashboard

The wheel ships `sap_cloud_sdk/compliance/grafana/agent-compliance-dashboard.template.json`
as package data. Load via `importlib.resources`:

```python
from importlib.resources import files
dash = files("sap_cloud_sdk.compliance.grafana") \
    .joinpath("agent-compliance-dashboard.template.json").read_text()
```

Import into Grafana, then set `${DS_PROMETHEUS}` and `${agent}` template
variables. Panels consume OTLP-exported metrics — no extra scrapers.

## Troubleshooting

**`AGTNotInstalledError` when constructing or evaluating.** The
compliance extra is not installed. Reinstall with
`pip install "sap_cloud_sdk[compliance]"`, or set
`prompt_injection_detection=False` and omit `policy_file` for a no-op
middleware.

**`ProfileValidationError` on `load_profile()`.** The YAML is missing a
required field (`id`, `intended_purpose`, `risk_class`) or `risk_class`
is not one of `prohibited|high|limited|minimal`. The loader is strict —
no legacy aliases (`agent_name`, `description`, `deployer`).

**`PolicyLoadError` on `from_paths(...)`.** Policy YAML violates the AGT
4.x schema. `PolicyRule.condition` must be a CEL string (AGT 3.x
dict-shaped conditions are rejected).

**Metrics not showing in Grafana.** Confirm the OTLP exporter target is
reachable and the Prometheus data source matches `${DS_PROMETHEUS}`.
