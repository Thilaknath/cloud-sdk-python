"""Agent profile loader and EU AI Act adapter.

Public API::

    from sap_cloud_sdk.compliance.profile import load_profile, check
"""

from sap_cloud_sdk.compliance.profile.eu_ai_act import check
from sap_cloud_sdk.compliance.profile.loader import load_profile


__all__ = ["load_profile", "check"]
