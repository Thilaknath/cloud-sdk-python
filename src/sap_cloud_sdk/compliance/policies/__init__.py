"""Policy YAML loading.

Public API::

    from sap_cloud_sdk.compliance.policies import load_policy, load_policies
"""

from sap_cloud_sdk.compliance.policies.loader import load_policies, load_policy


__all__ = ["load_policy", "load_policies"]
