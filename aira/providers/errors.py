"""Provider error types."""


class ProviderError(Exception):
    """Base exception for provider errors."""

    pass


class ProviderAuthenticationError(ProviderError):
    """Raised when authentication fails."""

    pass


class ProviderRateLimitError(ProviderError):
    """Raised when rate limit is exceeded."""

    pass


class ProviderAPIError(ProviderError):
    """Raised for general API errors."""

    pass
