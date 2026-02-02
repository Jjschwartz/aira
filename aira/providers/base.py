"""Base classes for LLM providers."""

from abc import ABC, abstractmethod
from typing import Iterator

from aira.content.types import ParsedSource


class BaseProvider(ABC):
    """Abstract base class for LLM providers with common functionality."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the provider name."""
        pass

    @abstractmethod
    def format_content(self, source: ParsedSource) -> list:
        """Format ParsedSource into provider-specific content format.

        Args:
            source: The parsed source to format

        Returns:
            Provider-specific content list for the API
        """
        pass

    @abstractmethod
    def get_completion(
        self,
        source: ParsedSource,
        system_prompt: str,
        max_tokens: int,
        model: str,
    ) -> str:
        """Get a completion from the LLM.

        Args:
            source: Parsed source content to process
            system_prompt: System prompt for the model
            max_tokens: Maximum tokens in response
            model: Model name to use

        Returns:
            The completion text

        Raises:
            ProviderAuthenticationError: If authentication fails
            ProviderRateLimitError: If rate limit exceeded
            ProviderAPIError: For other API errors
        """
        pass

    @abstractmethod
    def get_streaming_completion(
        self,
        source: ParsedSource,
        prompt: str,
        system_prompt: str | None,
        conversation_history: list | None,
        max_tokens: int,
        model: str,
    ) -> Iterator[str]:
        """Get a streaming completion from the LLM.

        Args:
            source: Parsed source content to process
            prompt: Current user message
            system_prompt: System prompt for the model
            conversation_history: List of previous messages
            max_tokens: Maximum tokens in response
            model: Model name to use

        Yields:
            Text chunks from the streaming response

        Raises:
            ProviderAuthenticationError: If authentication fails
            ProviderRateLimitError: If rate limit exceeded
            ProviderAPIError: For other API errors
        """
        pass
