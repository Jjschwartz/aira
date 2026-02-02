"""Source handlers for different content types.

This module provides a unified interface for handling different source types
(PDFs, HTML pages, etc.) and converting them to a normalized format for LLM processing.
"""

import logging
import mimetypes
from pathlib import Path
from urllib.parse import urljoin, urlparse

import click
import requests
from bs4 import BeautifulSoup, Tag
from readability import Document

from aira.config import config
from aira.content.types import ImageContent, ParsedSource, PDFContent, TextContent
from aira.types import SourceType

# Default max size for images to include
DEFAULT_IMAGE_MAX_BYTES = 1_000_000


def get_source_type(source: str) -> SourceType:
    """Get the type of source."""
    if source.startswith(("http://", "https://")):
        return "url"
    return "file"


def parse_source(
    source: str,
    image_max_bytes: int = DEFAULT_IMAGE_MAX_BYTES,
) -> ParsedSource:
    """Parse a source and return normalized content for LLM processing.

    Args:
        source: The source to parse (URL or file path)
        image_max_bytes: Maximum size for images to include (default 1MB)

    Returns:
        A ParsedSource containing the parsed content items
    """
    source_type = get_source_type(source)
    if source_type == "url":
        # It's a URL - determine if it's PDF or HTML
        if _is_pdf_url(source):
            output = handle_pdf_url(source)
        else:
            output = handle_html_url(source, image_max_bytes=image_max_bytes)
    else:
        # It's a file path
        file_path = Path(source)
        if not file_path.exists():
            raise ValueError(f"File does not exist: {file_path}")

        if file_path.suffix.lower() == ".pdf":
            output = handle_pdf_file(source)
        else:
            raise ValueError(f"Unsupported file type: {file_path.suffix}")

    # Log content type summary
    content_types = [type(item).__name__ for item in output.items]
    click.secho(
        f"Successfully loaded content: {content_types}",
        fg="green",
    )
    return output


def _is_pdf_url(url: str) -> bool:
    """Determine if a URL points to a PDF file."""
    parsed = urlparse(url)
    if parsed.path.lower().endswith(".pdf"):
        return True

    # Check Content-Type header (with a HEAD request to avoid downloading)
    try:
        response = requests.head(url, timeout=config.timeout, allow_redirects=True)
        content_type = response.headers.get("Content-Type", "").lower()
        return "application/pdf" in content_type
    except requests.RequestException:
        # If we can't check headers, assume it's HTML
        return False


def handle_pdf_url(source: str) -> ParsedSource:
    """Handle PDF from URL.

    Args:
        source: The URL to the PDF

    Returns:
        ParsedSource with PDFContent containing URL reference
    """
    try:
        # Download the PDF to get the bytes
        response = requests.get(source, timeout=config.timeout)
        response.raise_for_status()
        pdf_data = response.content

        return ParsedSource(
            items=[PDFContent(data=pdf_data, source_url=source)],
            source_url=source,
            source_type="url",
        )
    except Exception as e:
        raise RuntimeError(f"Failed to handle PDF URL {source}: {e}")


def handle_pdf_file(source: str) -> ParsedSource:
    """Handle PDF from local file.

    Args:
        source: Path to the PDF file

    Returns:
        ParsedSource with PDFContent containing file data
    """
    try:
        file_path = Path(source)

        # Read PDF file
        with open(file_path, "rb") as f:
            pdf_data = f.read()

        return ParsedSource(
            items=[PDFContent(data=pdf_data, source_url=None)],
            source_url=None,
            source_type="file",
        )
    except Exception as e:
        raise RuntimeError(f"Failed to handle PDF file {source}: {e}")


def handle_html_url(
    source: str,
    image_max_bytes: int = DEFAULT_IMAGE_MAX_BYTES,
) -> ParsedSource:
    """Handle HTML content from URL (blogs, articles, etc.).

    Extracts the main article content and any reasonable-sized images.

    Args:
        source: The URL to fetch
        image_max_bytes: Maximum size for images to include

    Returns:
        ParsedSource with TextContent and any ImageContent items
    """
    try:
        session = requests.Session()

        # Fetch the HTML content
        response = session.get(source, timeout=config.timeout)
        response.raise_for_status()

        # Extract article HTML and images
        text, images = _extract_html_with_images(
            response.text,
            source,
            image_max_bytes=image_max_bytes,
            session=session,
        )

        # Build content items
        items: list[TextContent | PDFContent | ImageContent] = [TextContent(text=text)]
        items.extend(images)

        return ParsedSource(
            items=items,
            source_url=source,
            source_type="url",
        )
    except Exception as e:
        raise RuntimeError(f"Failed to handle HTML URL {source}: {e}")


def _extract_html_with_images(
    html: str,
    base_url: str,
    *,
    image_max_bytes: int,
    session: requests.Session,
) -> tuple[str, list[ImageContent]]:
    """Extract article content and images from HTML.

    Uses readability-lxml to isolate the main article content,
    then extracts and downloads images that are within size limits.

    Args:
        html: The raw HTML content
        base_url: Base URL for resolving relative image URLs
        image_max_bytes: Maximum size for images to include
        session: Requests session for downloading images

    Returns:
        Tuple of (extracted_text, list_of_images)
    """
    # 1. Isolate article content using readability
    article_html = Document(html).summary()

    # 2. Parse and extract images
    soup = BeautifulSoup(article_html, "html.parser")
    images: list[ImageContent] = []

    for img in soup.find_all("img"):
        if not isinstance(img, Tag):
            continue
        src = img.get("src")
        if not isinstance(src, str):
            img.decompose()
            continue

        img_url = urljoin(base_url, src)
        try:
            resp = session.get(img_url, timeout=10)
            resp.raise_for_status()

            if len(resp.content) > image_max_bytes:
                logging.info(
                    "Omitting image %s (%d bytes > %d limit)",
                    img_url,
                    len(resp.content),
                    image_max_bytes,
                )
                img.decompose()
                continue

            # Determine media type
            content_type = resp.headers.get("Content-Type")
            if content_type:
                media_type = content_type.split(";")[0].strip()
            else:
                guessed = mimetypes.guess_type(img_url)[0]
                media_type = guessed or "image/*"

            # Add to images list
            images.append(ImageContent(data=resp.content, media_type=media_type))

            # Remove img tag from soup (we'll include image separately)
            img.decompose()

        except Exception as exc:
            logging.info("Failed to fetch image %s: %s", img_url, exc)
            img.decompose()

    # 3. Remove script and style elements
    for element in soup(["script", "style"]):
        element.decompose()

    # 4. Extract text
    text = soup.get_text()

    # 5. Clean up text (remove extra whitespace)
    lines = (line.strip() for line in text.splitlines())
    text = "\n".join(line for line in lines if line)

    return text, images
