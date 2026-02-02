"""Claude (Anthropic) LLM provider implementation."""

import base64
from typing import Iterator

import anthropic

from aira.content.types import ImageContent, ParsedSource, PDFContent, TextContent
from aira.providers.base import BaseProvider
from aira.providers.errors import (
    ProviderAPIError,
    ProviderAuthenticationError,
    ProviderRateLimitError,
)


class ClaudeProvider(BaseProvider):
    """Anthropic Claude provider implementation."""

    def __init__(self) -> None:
        self._client: anthropic.Anthropic | None = None

    @property
    def name(self) -> str:
        """Return the provider name."""
        return "claude"

    @property
    def client(self) -> anthropic.Anthropic:
        """Lazily initialize and return the Anthropic client."""
        if self._client is None:
            self._client = anthropic.Anthropic()
        return self._client

    def format_content(self, source: ParsedSource) -> list:
        content = []

        for item in source.items:
            if isinstance(item, TextContent):
                content.append({"type": "text", "text": item.text})

            elif isinstance(item, PDFContent):
                if item.source_url:
                    # PDF via URL
                    content.append(
                        {
                            "type": "document",
                            "source": {"type": "url", "url": item.source_url},
                        }
                    )
                else:
                    # PDF via base64
                    b64_data = base64.b64encode(item.data).decode("utf-8")
                    content.append(
                        {
                            "type": "document",
                            "source": {
                                "type": "base64",
                                "media_type": "application/pdf",
                                "data": b64_data,
                            },
                        }
                    )

            elif isinstance(item, ImageContent):
                b64_data = base64.b64encode(item.data).decode("utf-8")
                content.append(
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": item.media_type,
                            "data": b64_data,
                        },
                    }
                )

        return content

    def get_completion(
        self,
        source: ParsedSource,
        system_prompt: str,
        max_tokens: int,
        model: str,
    ) -> str:
        content = self.format_content(source)

        try:
            response = self.client.messages.create(
                max_tokens=max_tokens,
                system=[{"type": "text", "text": system_prompt}],
                messages=[{"role": "user", "content": content}],
                model=model,
            )
            return response.content[0].text

        except anthropic.AuthenticationError as e:
            raise ProviderAuthenticationError(
                f"Claude authentication failed: {e}"
            ) from e
        except anthropic.RateLimitError as e:
            raise ProviderRateLimitError(f"Claude rate limit exceeded: {e}") from e
        except anthropic.APIError as e:
            raise ProviderAPIError(f"Claude API error: {e}") from e

    def get_streaming_completion(
        self,
        source: ParsedSource,
        prompt: str,
        system_prompt: str | None,
        conversation_history: list | None,
        max_tokens: int,
        model: str,
    ) -> Iterator[str]:
        source_content = self.format_content(source)

        # Build messages from conversation history
        messages = []
        if conversation_history:
            messages.extend(conversation_history)

        # Add current message with source content and user prompt
        content = source_content + [{"type": "text", "text": prompt}]
        messages.append({"role": "user", "content": content})

        try:
            response = self.client.messages.create(
                max_tokens=max_tokens,
                messages=messages,
                model=model,
                system=system_prompt,
                stream=True,
            )

            for chunk in response:
                if chunk.type == "content_block_delta" and hasattr(chunk.delta, "text"):
                    yield chunk.delta.text

        except anthropic.AuthenticationError as e:
            raise ProviderAuthenticationError(
                f"Claude authentication failed: {e}"
            ) from e
        except anthropic.RateLimitError as e:
            raise ProviderRateLimitError(f"Claude rate limit exceeded: {e}") from e
        except anthropic.APIError as e:
            raise ProviderAPIError(f"Claude API error: {e}") from e
