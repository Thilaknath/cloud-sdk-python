"""Custom exceptions for SAP Compliance module."""


class ComplianceError(Exception):
    """Base exception for compliance operations."""

    pass


class PolicyLoadError(ComplianceError):
    """Raised when a policy file cannot be loaded or parsed."""

    pass


class ProfileValidationError(ComplianceError):
    """Raised when an agent profile fails validation."""

    pass


class AnnexIVGenerationError(ComplianceError):
    """Raised when Annex IV technical documentation generation fails."""

    pass


class AGTNotInstalledError(ComplianceError):
    """Raised when the ``agent-governance-toolkit-core`` extra is not installed."""

    pass
