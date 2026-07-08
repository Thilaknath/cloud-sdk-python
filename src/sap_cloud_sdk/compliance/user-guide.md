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

Missing extra raises `AGTNotInstalledError` on client construction with an
actionable message.

## Quick start

```python
from sap_cloud_sdk.compliance import create_client, ComplianceConfig

config = ComplianceConfig(
    agent_name="procurement-sourcing",
    policy_file="policies/sourcing.yaml",
    profile_file="policies/profile-sourcing.yaml",
)
client = create_client(config=config)

report = client.evaluate(
    prompt="Find a vendor for widgets",
    action="tool:vendor.search",
    context={"tenant": "acme"},
)
if not report.decision.allowed:
    raise PermissionError(report.decision.reason)
```

## Configuration

See `ComplianceConfig` for the full field list. Common fields:

| Field | Purpose |
|---|---|
| `agent_name` | Stable identifier; appears in telemetry and audit records. |
| `policy_file` | YAML consumed by AGT's `PolicyEngine`. |
| `profile_file` | Agent profile YAML — risk class, purpose, data categories. |
| `prompt_injection_detection` | Wraps inbound prompts in AGT's detector. |
| `fail_closed` | Deny on evaluator exception (default `True`). |

## API reference

Public re-exports from `sap_cloud_sdk.compliance`:

- `create_client(config=..., agent_name=..., ...)` — factory.
- `ComplianceClient` — main client.
- `ComplianceConfig` — configuration dataclass.
- `AgentProfile` — profile dataclass.
- `PolicyDecision`, `ComplianceReport` — result types.
- Exceptions: `ComplianceError`, `PolicyLoadError`, `ProfileValidationError`,
  `AnnexIVGenerationError`, `AGTNotInstalledError`.

## Common scenarios

### Annex IV documentation

```bash
python -m sap_cloud_sdk.compliance.annex_iv /path/to/agent-repo
```

Emits a Markdown file suitable for the EU AI Act Article 11 technical
documentation obligation. Wire it into CI via the reusable workflow at
`.github/workflows/annex-iv-reusable.yml`:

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

Wraps AGT's `EUAIActRiskClassifier`. Use `result.risk_level` (a
`RiskLevel` enum) to gate deployment or feed Annex IV Section 3.

### Policy stages

`evaluate()` accepts `stage=` (`pre_input`, `pre_tool`, `post_tool`,
`pre_output`). Rules in the loaded policy file filter by matching
`stage`. Default is `pre_tool`.

### Grafana dashboard

Copy `src/sap_cloud_sdk/compliance/grafana/agent-compliance-dashboard.template.json`
into your Grafana instance, then set `${DS_PROMETHEUS}` and `${agent}`
template variables. Panels consume OTLP-exported metrics — no extra
scrapers required.

## Troubleshooting

**`AGTNotInstalledError` on import.** The compliance extra is not
installed. Reinstall with `pip install "sap_cloud_sdk[compliance]"`.

**`ProfileValidationError` on `load_profile()`.** The YAML is missing a
required field (`risk_class`, `purpose`) or `risk_class` is not one of
`prohibited|high|limited|minimal`.

**Metrics not showing in Grafana.** Confirm the OTLP exporter target is
reachable and the Prometheus data source name matches the template's
`${DS_PROMETHEUS}` placeholder.
