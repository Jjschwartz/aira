import base64
import io
import re
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import fitz
import requests
from PIL import Image

# TODO: remove the parse completion tag (as it's been replaced by pydantic validation)


def parse_completion_tag(completion: str, tag: str) -> list[str]:
    """Parse text between <tag></tag> tags in completion."""
    # ref: https://stackoverflow.com/questions/45527889/how-do-i-use-f-string-with-regex-in-python
    regex_pattern = rf"(?<=<{tag}>)(.*?)(?:</{tag}>)"
    # DOTALL flag makes '.' regex also match new lines
    matches = re.findall(regex_pattern, completion, flags=re.DOTALL)
    return matches


@contextmanager
def download_pdf_to_temp_file(url: str, timeout: int = 10) -> Iterator[Path]:
    """Downloads a PDF from a URL to a temporary directory."""
    response = requests.get(url, timeout=timeout)

    with tempfile.TemporaryDirectory() as temp_dir:
        temp_file_path = Path(temp_dir) / "downloaded_paper.pdf"

        with open(temp_file_path, "wb") as file:
            file.write(response.content)

        yield temp_file_path


def read_pdf_from_url(url: str, timeout: int = 10) -> list[str]:
    """Extract text from PDF file at given URL."""
    with download_pdf_to_temp_file(url, timeout=timeout) as pdf_path:
        pdf_text = read_pdf(pdf_path)
    return pdf_text


def read_pdf(pdf_path: Path) -> list[str]:
    """Extract text from pdf file.

    Returns list of strings, where each string in list is a single page of the pdf.
    """
    # TODO properly handle ordering
    # Ref (points out issue): https://pymupdftest.readthedocs.io/en/stable/recipes-text.html
    # Ref (possible solution): https://code.activestate.com/recipes/580626-pdf-text-extraction-using-fitz-mupdf-pymupdf/
    doc = fitz.open(pdf_path)
    text_pages = []
    for page in doc:
        text = page.get_text()
        text_pages.append(text)
    return text_pages


def pdf_to_base64_pngs(
    pdf_path: Path, quality: int = 75, max_size: tuple[int, int] = (1024, 1024)
) -> list[str]:
    """Converts a PDF file into list of base64 PNG images (one per page in the PDF)"""
    doc = fitz.open(pdf_path)

    base64_encoded_pngs = []
    for page_num in range(doc.page_count):
        page = doc.load_page(page_num)

        # Render the page as a PNG image
        pix = page.get_pixmap(matrix=fitz.Matrix(300 / 72, 300 / 72))

        image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        if image.size[0] > max_size[0] or image.size[1] > max_size[1]:
            image.thumbnail(max_size, Image.Resampling.LANCZOS)

        # Convert the PIL Image to base64-encoded PNG
        image_data = io.BytesIO()
        image.save(image_data, format="PNG", optimize=True, quality=quality)
        image_data.seek(0)
        base64_encoded = base64.b64encode(image_data.getvalue()).decode("utf-8")
        base64_encoded_pngs.append(base64_encoded)

    doc.close()
    return base64_encoded_pngs
