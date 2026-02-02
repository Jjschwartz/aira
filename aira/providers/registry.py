"""Provider registry for managing and selecting LLM providers."""

from typing import TYPE_CHECKING

from aira.providers.base import BaseProvider
from aira.providers.errors import ProviderError

if TYPE_CHECKING:
    pass

# Registry of provider name -> provider class
_PROVIDER_REGISTRY: dict[str, type[BaseProvider]] = {}

# Cached provider instances
_PROVIDER_INSTANCES: dict[str, BaseProvider] = {}

# Model name patterns for auto-detection
MODEL_PATTERNS: dict[str, list[str]] = {
    "claude": ["claude-"],
    "openai": ["gpt-", "o1-", "o3-"],
    "gemini": ["gemini-"],
}


def register_provider(name: str, provider_class: type[BaseProvider]) -> None:
    """Register a provider class.

    Args:
        name: The provider name (e.g., "claude", "openai", "gemini")
        provider_class: The provider class to register
    """
    _PROVIDER_REGISTRY[name] = provider_class


def detect_provider(model_name: str) -> str:
    """Detect the provider name from a model name.

    Args:
        model_name: The model name (e.g., "claude-opus-4-5-20251101")

    Returns:
        The provider name (e.g., "claude")

    Raises:
        ProviderError: If no provider matches the model name
    """
    model_lower = model_name.lower()
    for provider_name, patterns in MODEL_PATTERNS.items():
        if any(pattern in model_lower for pattern in patterns):
            return provider_name

    raise ProviderError(
        f"Unknown provider for model: {model_name}. "
        f"Supported patterns: {MODEL_PATTERNS}"
    )


def get_provider(
    provider_name: str | None = None, model_name: str | None = None
) -> BaseProvider:
    """Get a provider instance by name or auto-detect from model name.

    Args:
        provider_name: Explicit provider name (e.g., "claude")
        model_name: Model name for auto-detection if provider_name not given

    Returns:
        A provider instance

    Raises:
        ProviderError: If provider cannot be found or instantiated
    """
    # Determine provider name
    if provider_name is None:
        if model_name is None:
            raise ProviderError("Either provider_name or model_name must be specified")
        provider_name = detect_provider(model_name)

    # Check cache
    if provider_name in _PROVIDER_INSTANCES:
        return _PROVIDER_INSTANCES[provider_name]

    # Get provider class
    if provider_name not in _PROVIDER_REGISTRY:
        available = list(_PROVIDER_REGISTRY.keys())
        raise ProviderError(
            f"Provider '{provider_name}' not registered. "
            f"Available providers: {available}"
        )

    provider_class = _PROVIDER_REGISTRY[provider_name]

    # Instantiate and cache
    try:
        instance = provider_class()
        _PROVIDER_INSTANCES[provider_name] = instance
        return instance
    except Exception as e:
        raise ProviderError(
            f"Failed to instantiate provider '{provider_name}': {e}"
        ) from e


def list_providers() -> list[str]:
    """List all registered provider names.

    Returns:
        List of registered provider names
    """
    return list(_PROVIDER_REGISTRY.keys())


def clear_cache() -> None:
    """Clear the provider instance cache. Useful for testing."""
    _PROVIDER_INSTANCES.clear()
