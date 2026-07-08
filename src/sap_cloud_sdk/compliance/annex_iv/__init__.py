"""Annex IV technical documentation generator.

Public API::

    from sap_cloud_sdk.compliance.annex_iv import regenerate, AnnexIVOptions

CLI::

    python -m sap_cloud_sdk.compliance.annex_iv <repo-root>
"""

from sap_cloud_sdk.compliance.annex_iv.generator import AnnexIVOptions, regenerate


__all__ = ["regenerate", "AnnexIVOptions"]
