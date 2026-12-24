class ApplicationError(Exception):
    pass


class InfrastructureError(ApplicationError):
    pass


class AINotConfiguredError(InfrastructureError):
    """No API key is configured for the language model."""


class AIQuotaError(InfrastructureError):
    """The free quota of the language model is exhausted."""


class AIServiceError(InfrastructureError):
    """The language model failed or returned an unusable answer."""


class VideoRenderError(InfrastructureError):
    """The explanatory video could not be produced."""
