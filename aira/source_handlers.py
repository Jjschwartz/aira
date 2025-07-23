"""Source handlers for different content types.

This module provides a unified interface for handling different source types
(PDFs, HTML pages, etc.) and converting them to a normalized format for LLM processing.
"""

import base64
from pathlib import Path
from urllib.parse import urlparse

import click
import requests
from bs4 import BeautifulSoup

from aira.config import config
from aira.types import ContentT, SourceType


def get_source_type(source: str) -> SourceType:
    """Get the type of source."""
    if source.startswith(("http://", "https://")):
        return "url"
    return "file"


def parse_source(source: str) -> ContentT:
    """Parse a source and return normalized content for LLM processing.

    Args:
        source: The source to parse (URL or file path)

    Returns:
        A dictionary in LLM message block format with normalized content
    """
    source_type = get_source_type(source)
    if source_type == "url":
        # It's a URL - determine if it's PDF or HTML
        if _is_pdf_url(source):
            output = handle_pdf_url(source)
        else:
            output = handle_html_url(source)
    else:
        # It's a file path
        file_path = Path(source)
        if not file_path.exists():
            raise ValueError(f"File does not exist: {file_path}")

        if file_path.suffix.lower() == ".pdf":
            output = handle_pdf_file(source)
        else:
            raise ValueError(f"Unsupported file type: {file_path.suffix}")

    click.secho(
        f"Successfully loaded content of type: {output.get('type', 'unknown')}",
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


def handle_pdf_url(source: str) -> ContentT:
    """Handle PDF from URL."""
    try:
        # For PDF URLs, we can use the URL directly in the message block
        return {"type": "document", "source": {"type": "url", "url": source}}
    except Exception as e:
        raise RuntimeError(f"Failed to handle PDF URL {source}: {e}")


def handle_pdf_file(source: str) -> ContentT:
    """Handle PDF from local file."""
    try:
        file_path = Path(source)

        # Read PDF file and encode as base64
        with open(file_path, "rb") as f:
            pdf_data = f.read()

        base64_data = base64.b64encode(pdf_data).decode("utf-8")

        return {
            "type": "document",
            "source": {
                "type": "base64",
                "media_type": "application/pdf",
                "data": base64_data,
            },
        }
    except Exception as e:
        raise RuntimeError(f"Failed to handle PDF file {source}: {e}")


def handle_html_url(source: str) -> ContentT:
    """Handle HTML content from URL (blogs, articles, etc.)."""
    try:
        # Fetch the HTML content
        response = requests.get(source, timeout=config.timeout)
        response.raise_for_status()

        # Parse HTML and extract text content
        soup = BeautifulSoup(response.content, "html.parser")

        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()

        # Extract text
        text = soup.get_text()

        # Clean up text (remove extra whitespace)
        lines = (line.strip() for line in text.splitlines())
        text = "\n".join(line for line in lines if line)

        # Return as text content (not document type since it's extracted text)
        return {"type": "text", "text": text}
    except Exception as e:
        raise RuntimeError(f"Failed to handle HTML URL {source}: {e}")
