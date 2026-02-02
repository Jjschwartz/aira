"""
parser.py – Extract article‑style text (and reasonable‑sized images) from
either a URL (HTML or PDF) or a local file path.

Public API
----------
parse_source(source: str,
             *,
             model_name: str | None = None,
             token_limit: int | None = None,
             image_max_bytes: int = 1_000_000) -> str

Raises
------
ParseSourceError – for any network / file / parsing / size error that
should be handled by the caller.
"""

from __future__ import annotations

import base64
import io
import logging
import mimetypes
import os
import re
from urllib.parse import urljoin, urlparse

import html2text
import pdfplumber
import requests
import tiktoken
from bs4 import BeautifulSoup, NavigableString, Tag
from readability import Document


class ParseSourceError(RuntimeError):
    """Raised when `parse_source` cannot return usable content."""


# --- Model context‑window lookup ------------------------------------------------

MODEL_TOKEN_LIMITS: dict[str, int] = {
    # OpenAI
    # TODO: add OpenAI models
    # Anthropic
    "claude-4-opus-20250219": 200_000,
    "claude-4-sonnet-20250219": 200_000,
    # Google
    # TODO: add Google models
}


# --- Helpers -------------------------------------------------------------------


def _is_url(path: str) -> bool:
    return urlparse(path).scheme in {"http", "https"}


def _estimate_tokens(text: str, model_name: str | None) -> int:
    """
    Return an estimated token count.

    • If `tiktoken` and a matching model codec are available, use it.
    • Otherwise fall back to cl100k_base (≈ OpenAI tokens).
    • If that is unavailable, approximate as words * 1.3.
    """
    if tiktoken is not None:
        try:
            enc = tiktoken.encoding_for_model(model_name) if model_name else None
        except KeyError:
            enc = None
        if enc is None:
            enc = tiktoken.get_encoding("cl100k_base")
        return len(enc.encode(text))

    # cruder but safe fall‑back
    rough_tokens = int(len(text.split()) * 1.3)
    return rough_tokens


def _extract_pdf_text(pdf_file: io.BytesIO | io.BufferedReader) -> str:
    """
    Extract text from a PDF; raise if it appears to be image‑only.
    """
    print("Extracting text from PDF")
    texts: list[str] = []
    with pdfplumber.open(pdf_file) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text(x_tolerance=1, y_tolerance=1) or ""
            texts.append(page_text)

    full_text = "\n".join(texts).strip()
    if not full_text:
        raise ParseSourceError(
            "PDF appears to be image‑only (no extractable text). "
            "OCR was requested to be skipped."
        )
    return full_text


def _embed_img_markdown(img_bytes: bytes, mime_type: str) -> str:
    """
    Return a Markdown inline‑image string with embedded base64 data.
    """
    print(f"Embedding image {mime_type}")
    b64 = base64.b64encode(img_bytes).decode("ascii")
    return f"![image](data:{mime_type};base64,{b64})"


def _extract_html_with_images(
    html: str,
    base_url: str,
    *,
    image_max_bytes: int,
    session: requests.Session,
) -> str:
    """
    • Isolate the “main article” using *readability‑lxml*.
    • Replace each `<img>` with an embedded base64 version if ≤ `image_max_bytes`;
      otherwise drop the image.
    • Convert to Markdown if *html2text* is installed; else return raw text.
    """
    print(f"Extracting HTML with images from {base_url}")
    # 1️⃣   Isolate article content
    article_html = Document(html).summary()

    # 2️⃣   Inline or drop images
    soup = BeautifulSoup(article_html, "html.parser")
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
                    "Omitting image %s (%d bytes > %d limit)",
                    img_url,
                    len(resp.content),
                    image_max_bytes,
                )
                img.decompose()
                continue
            mime = (
                resp.headers.get("Content-Type")
                or mimetypes.guess_type(img_url)[0]
                or "image/*"
            )
            img_markdown = _embed_img_markdown(resp.content, mime)
            img.replace_with(NavigableString(img_markdown))
        except Exception as exc:  # pylint: disable=broad-except
            logging.info("Failed to inline image %s: %s", img_url, exc)
            img.decompose()

    processed_html = str(soup)

    # 3️⃣   HTML → Markdown / plain text
    if html2text is not None:
        h = html2text.HTML2Text()
        h.ignore_links = False
        h.ignore_images = False
        markdown = h.handle(processed_html)
        # Strip redundant blank lines introduced by html2text
        markdown = re.sub(r"\n{3,}", "\n\n", markdown).strip()
        return markdown
    else:
        # Readability output is reasonably clean HTML – return its visible text.
        return soup.get_text("\n", strip=True)


# --- Public function -----------------------------------------------------------


def parse_source(
    source: str,
    *,
    model_name: str | None = None,
    token_limit: int | None = None,
    image_max_bytes: int = 1_000_000,
) -> str:
    """
    Extracts the main textual content (plus small inlined images) from a URL
    or local file *source* and returns it **as a single string**.

    Parameters
    ----------
    source
        URL or local file path pointing to a PDF or HTML document.
    model_name
        Name of the target LLM model (e.g. "gpt-4o").  Used only to
        determine the default token limit.
    token_limit
        Hard cap on the number of tokens allowed in the returned string.
        If *None*, the limit is looked up from `MODEL_TOKEN_LIMITS`
        or defaults to 200 000.
    image_max_bytes
        Maximum size (in bytes) of each image to inline.  Larger images
        are omitted with a log entry.

    Returns
    -------
    str
        The extracted, *ready‑for‑LLM* content.

    Raises
    ------
    ParseSourceError
        On any IO, parsing, or size error.  The caller is expected to
        handle or propagate.
    """
    session = requests.Session()

    if token_limit is None:
        token_limit = (
            MODEL_TOKEN_LIMITS.get(model_name, 100_000) if model_name else 100_000
        )
    resolved_limit = token_limit

    # ──────────────────────────────────────────────────────────────────────────
    try:
        print(f"Parsing source {source}")
        if _is_url(source):
            response = session.get(source, timeout=20)
            response.raise_for_status()
            content_type = response.headers.get("Content-Type", "")
            content = response.content

            is_pdf = "application/pdf" in content_type or urlparse(
                source
            ).path.lower().endswith(".pdf")
            if is_pdf:
                text = _extract_pdf_text(io.BytesIO(content))
            else:
                text = _extract_html_with_images(
                    response.text,
                    source,
                    image_max_bytes=image_max_bytes,
                    session=session,
                )
        else:  # local file path
            if not os.path.exists(source):
                raise ParseSourceError(f"File not found: {source!r}")

            if source.lower().endswith(".pdf"):
                with open(source, "rb") as fh:
                    text = _extract_pdf_text(fh)
            else:
                with open(source, "r", encoding="utf-8", errors="ignore") as fh:
                    html = fh.read()
                text = _extract_html_with_images(
                    html,
                    f"file://{os.path.abspath(source)}",
                    image_max_bytes=image_max_bytes,
                    session=session,
                )

        # ── Token‑budget enforcement ─────────────────────────────────────────
        n_tokens = _estimate_tokens(text, model_name)
        if n_tokens > resolved_limit:
            raise ParseSourceError(
                f"Extracted content is {n_tokens:,} tokens, "
                f"which exceeds the limit of {resolved_limit:,}."
            )

        return text

    except requests.exceptions.RequestException as exc:
        raise ParseSourceError(f"Network error retrieving {source!r}: {exc}") from exc
    except ParseSourceError:
        raise  # re‑raise unchanged
    except Exception as exc:  # pylint: disable=broad-except
        raise ParseSourceError(
            f"Unexpected failure while parsing {source!r}: {exc}"
        ) from exc


# ------------------------------------------------------------------------------


if __name__ == "__main__":  # simple smoke test
    import sys

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    if len(sys.argv) < 2:
        print("Usage: python parser.py <url-or-path> [model_name]")
        sys.exit(1)

    try:
        out = parse_source(
            sys.argv[1], model_name=sys.argv[2] if len(sys.argv) > 2 else None
        )
        print(out[:1_000] + ("\n… [truncated]" if len(out) > 1_000 else ""))
    except ParseSourceError as e:
        print("ERROR:", e)
