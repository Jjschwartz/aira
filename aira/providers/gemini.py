"""Google Gemini LLM provider implementation."""

import base64
import os
from typing import Iterator, cast

from google import genai
from google.genai import types

from aira.content.types import ImageContent, ParsedSource, PDFContent, TextContent
from aira.providers.base import BaseProvider
from aira.providers.errors import (
    ProviderAPIError,
    ProviderAuthenticationError,
    ProviderRateLimitError,
)


class GeminiProvider(BaseProvider):
    """Google Gemini provider implementation."""

    def __init__(self) -> None:
        self._client: genai.Client | None = None

    @property
    def name(self) -> str:
        """Return the provider name."""
        return "gemini"

    @property
    def client(self) -> genai.Client:
        """Lazily initialize and return the Gemini client."""
        if self._client is None:
            api_key = os.environ.get("GEMINI_API_KEY")
            self._client = genai.Client(api_key=api_key)
        return self._client

    def format_content(self, source: ParsedSource) -> list[types.Part]:
        parts: list[types.Part] = []

        for item in source.items:
            if isinstance(item, TextContent):
                parts.append(types.Part.from_text(text=item.text))

            elif isinstance(item, PDFContent):
                # Gemini uses inline_data format
                b64_data = base64.b64encode(item.data).decode("utf-8")
                parts.append(
                    types.Part.from_bytes(
                        data=base64.b64decode(b64_data),
                        mime_type="application/pdf",
                    )
                )

            elif isinstance(item, ImageContent):
                parts.append(
                    types.Part.from_bytes(
                        data=item.data,
                        mime_type=item.media_type,
                    )
                )

        return parts

    def get_completion(
        self,
        source: ParsedSource,
        system_prompt: str,
        max_tokens: int,
        model: str,
    ) -> str:
        parts = self.format_content(source)

        try:
            response = self.client.models.generate_content(
                model=model,
                contents=types.Content(role="user", parts=parts),
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    max_output_tokens=max_tokens,
                ),
            )
            return response.text or ""

        except Exception as e:
            error_str = str(e).lower()
            if "unauthenticated" in error_str or "authentication" in error_str:
                raise ProviderAuthenticationError(
                    f"Gemini authentication failed: {e}"
                ) from e
            if "resource_exhausted" in error_str or "quota" in error_str:
                raise ProviderRateLimitError(f"Gemini rate limit exceeded: {e}") from e
            raise ProviderAPIError(f"Gemini API error: {e}") from e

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

        try:
            # Build conversation contents
            contents: list[types.Content] = []

            # Add conversation history
            if conversation_history:
                for msg in conversation_history:
                    role = msg["role"]
                    msg_content = msg.get("content", [])
                    # Convert role names and extract text
                    gemini_role = "user" if role == "user" else "model"
                    if isinstance(msg_content, list):
                        text_parts = [
                            c.get("text", "")
                            for c in msg_content
                            if c.get("type") == "text"
                        ]
                        text = " ".join(text_parts)
                    else:
                        text = str(msg_content)
                    contents.append(
                        types.Content(
                            role=gemini_role,
                            parts=[types.Part.from_text(text=text)],
                        )
                    )

            # Add current message with source content and prompt
            current_parts = source_content + [types.Part.from_text(text=prompt)]
            contents.append(types.Content(role="user", parts=current_parts))

            response = self.client.models.generate_content_stream(
                model=model,
                contents=cast(types.ContentListUnionDict, contents),
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    max_output_tokens=max_tokens,
                ),
            )

            for chunk in response:
                if chunk.text:
                    yield chunk.text

        except Exception as e:
            error_str = str(e).lower()
            if "unauthenticated" in error_str or "authentication" in error_str:
                raise ProviderAuthenticationError(
                    f"Gemini authentication failed: {e}"
                ) from e
            if "resource_exhausted" in error_str or "quota" in error_str:
                raise ProviderRateLimitError(f"Gemini rate limit exceeded: {e}") from e
            raise ProviderAPIError(f"Gemini API error: {e}") from e
