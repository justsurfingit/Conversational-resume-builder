class ResumeBuilderError(Exception):
    """Base package exception."""


class ConfigurationError(ResumeBuilderError):
    """Raised when required runtime configuration is missing."""


class PipelineError(ResumeBuilderError):
    """Raised when a pipeline stage fails."""

