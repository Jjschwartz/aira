"""OpenAI LLM provider implementation."""

import base64
from typing import Iterator

import openai

from aira.content.types import ImageContent, ParsedSource, PDFContent, TextContent
from aira.providers.base import BaseProvider
from aira.providers.errors import (
    ProviderAPIError,
    ProviderAuthenticationError,
    ProviderRateLimitError,
)


class OpenAIProvider(BaseProvider):
    """OpenAI provider implementation."""

    def __init__(self) -> None:
        self._client: openai.OpenAI | None = None

    @property
    def name(self) -> str:
        """Return the provider name."""
        return "openai"

    @property
    def client(self) -> openai.OpenAI:
        """Lazily initialize and return the OpenAI client."""
        if self._client is None:
            self._client = openai.OpenAI()
        return self._client

    def format_content(self, source: ParsedSource) -> list:
        content = []

        for item in source.items:
            if isinstance(item, TextContent):
                content.append({"type": "text", "text": item.text})

            elif isinstance(item, PDFContent):
                # OpenAI uses file format with data URL
                b64_data = base64.b64encode(item.data).decode("utf-8")
                content.append(
                    {
                        "type": "file",
                        "file": {
                            "file_data": f"data:application/pdf;base64,{b64_data}",
                            "filename": "document.pdf",
                        },
                    }
                )

            elif isinstance(item, ImageContent):
                # OpenAI uses image_url with data URL
                b64_data = base64.b64encode(item.data).decode("utf-8")
                content.append(
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{item.media_type};base64,{b64_data}",
                            "detail": "auto",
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
            response = self.client.chat.completions.create(
                model=model,
                max_tokens=max_tokens,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": content},
                ],
            )
            return response.choices[0].message.content or ""

        except openai.AuthenticationError as e:
            raise ProviderAuthenticationError(
                f"OpenAI authentication failed: {e}"
            ) from e
        except openai.RateLimitError as e:
            raise ProviderRateLimitError(f"OpenAI rate limit exceeded: {e}") from e
        except openai.APIError as e:
            raise ProviderAPIError(f"OpenAI API error: {e}") from e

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

        # Build messages
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        # Add conversation history, converting from Claude format if needed
        if conversation_history:
            for msg in conversation_history:
                role = msg["role"]
                content = msg.get("content", [])
                # Extract text from content blocks
                if isinstance(content, list):
                    text_parts = [
                        c.get("text", "") for c in content if c.get("type") == "text"
                    ]
                    text = " ".join(text_parts)
                else:
                    text = str(content)
                messages.append({"role": role, "content": text})

        # Add current message with source content and user prompt
        current_content = source_content + [{"type": "text", "text": prompt}]
        messages.append({"role": "user", "content": current_content})

        try:
            response = self.client.chat.completions.create(
                model=model,
                max_tokens=max_tokens,
                messages=messages,
                stream=True,
            )

            for chunk in response:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

        except openai.AuthenticationError as e:
            raise ProviderAuthenticationError(
                f"OpenAI authentication failed: {e}"
            ) from e
        except openai.RateLimitError as e:
            raise ProviderRateLimitError(f"OpenAI rate limit exceeded: {e}") from e
        except openai.APIError as e:
            raise ProviderAPIError(f"OpenAI API error: {e}") from e
