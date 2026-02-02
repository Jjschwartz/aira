"""Provider-agnostic content types for LLM processing."""

from dataclasses import dataclass
from typing import Literal


@dataclass
class TextContent:
    """Plain text content."""

    text: str


@dataclass
class PDFContent:
    """PDF document content."""

    data: bytes
    source_url: str | None = None


@dataclass
class ImageContent:
    """Image content with media type information."""

    data: bytes
    media_type: str  # "image/png", "image/jpeg", etc.


ContentItem = TextContent | PDFContent | ImageContent


@dataclass
class ParsedSource:
    """Container for parsed source content.

    Contains a list of content items (text, PDFs, images) along with
    metadata about the source.
    """

    items: list[ContentItem]
    source_url: str | None
    source_type: Literal["url", "file"]
