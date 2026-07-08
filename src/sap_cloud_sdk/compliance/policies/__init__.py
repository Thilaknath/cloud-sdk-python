"""Policy YAML loading.

Public API::

    from sap_cloud_sdk.compliance.policies import load_engine, load_policy_objects
"""

from sap_cloud_sdk.compliance.policies.loader import load_engine, load_policy_objects


__all__ = ["load_engine", "load_policy_objects"]
