# LLM API Document Handling Comparison

A technical comparison of how Claude (Anthropic), ChatGPT (OpenAI), and Gemini (Google) handle documents with images.

## Executive Summary

All three major LLM providers now support native PDF processing with vision capabilities. The key differences are:

| Feature | Claude | OpenAI | Gemini |
|---------|--------|--------|--------|
| Max file size | 32MB | 50MB | 50MB (100MB inline) |
| Max pages | 100 | Not specified | 1000 |
| Text extraction | Yes (combined with vision) | Yes (combined with vision) | Yes (free, separate from vision) |
| Native text free | No | No | **Yes** |
| Resolution control | No | Low/High | Low/Medium/High per part |
| Prompt caching | Yes | No native | No native |
| Files API | Yes (beta) | Yes | Yes (48hr expiry) |

---

## Claude (Anthropic)

### How PDFs Are Processed

Claude processes PDFs by:
1. Converting each page into an image
2. Extracting text from each page
3. Providing both to the model simultaneously

This dual approach allows Claude to understand both textual content AND visual elements (charts, diagrams, tables, layouts).

### Submission Methods

**1. URL Reference** (simplest)
```python
{
    "type": "document",
    "source": {
        "type": "url",
        "url": "https://example.com/paper.pdf"
    }
}
```

**2. Base64 Encoding** (local files)
```python
{
    "type": "document",
    "source": {
        "type": "base64",
        "media_type": "application/pdf",
        "data": "<base64_encoded_pdf>"
    }
}
```

**3. Files API** (for reuse, requires beta header)
```python
{
    "type": "document",
    "source": {
        "type": "file",
        "file_id": "file_abc123"
    }
}
```

### Token Costs

- **Text tokens**: Standard tokenization of extracted text
- **Image tokens**: Each page converted to image, using vision token calculation
- **Typical cost**: 1,500-3,000 tokens per page depending on content density
- **No additional PDF fees** beyond standard token pricing

### Limits

- Maximum request size: 32MB
- Maximum pages per request: 100
- No password-protected/encrypted PDFs

### Key Features

- **Prompt Caching**: Add `"cache_control": {"type": "ephemeral"}` to cache PDFs for repeated queries (5-minute TTL)
- **Batch Processing**: Use Message Batches API for high-volume workflows
- **Citations**: Can reference specific locations in the document

### Images in HTML/Webpages

Use image content blocks:
```python
{
    "type": "image",
    "source": {
        "type": "base64",
        "media_type": "image/png",  # or image/jpeg, image/gif, image/webp
        "data": "<base64_encoded_image>"
    }
}
```

Or via URL:
```python
{
    "type": "image",
    "source": {
        "type": "url",
        "url": "https://example.com/image.png"
    }
}
```

### Best Practices for Claude

1. Place PDFs before text prompts in the message
2. Use standard fonts in documents
3. Ensure text is clear and legible
4. Rotate pages to proper upright orientation
5. Use logical page numbers in prompts
6. Enable prompt caching for repeated analysis
7. Split large PDFs into chunks if hitting limits

---

## OpenAI (ChatGPT)

### How PDFs Are Processed

OpenAI extracts both text and images from PDFs. For each page, the system provides:
1. Extracted text content
2. An image of the page (regardless of whether it contains images)

This ensures the model can understand visual layouts, diagrams, and charts that may not be captured in text.

### Submission Methods

**1. Files API** (upload first, then reference)
```python
# Upload
file = client.files.create(file=open("paper.pdf", "rb"), purpose="assistants")

# Reference in request
{
    "type": "file",
    "file": {
        "file_id": file.id
    }
}
```

**2. Base64 Encoding** (inline)
```python
{
    "type": "file",
    "file": {
        "file_data": "data:application/pdf;base64,<base64_encoded_pdf>",
        "filename": "paper.pdf"
    }
}
```

**3. URL-based** (as of July 2025)
```python
# Upload from URL
file = client.files.create(
    file=None,
    purpose="assistants",
    content_url="https://example.com/paper.pdf"
)
```

### Token Costs

- **Text tokens**: Based on extracted text length (~1,300-1,500 tokens per 1,000 words)
- **Image tokens**: 85 tokens for low-res (<512x512), more for high-res
- **Combined**: PDFs consume significantly more tokens than plain text due to per-page images

### Limits

- Maximum file size: 50MB per file
- Maximum total content: 50MB per request
- Supported models: Only vision-capable models (gpt-4o, gpt-4o-mini, o1, etc.)

### Key Features

- **Visual Retrieval** (Enterprise only): Full visual understanding of embedded images
- **Multi-file support**: Can upload multiple files in one request

### Images in HTML/Webpages

Use image_url in content:
```python
{
    "type": "image_url",
    "image_url": {
        "url": "data:image/png;base64,<base64_encoded_image>",
        "detail": "high"  # or "low" or "auto"
    }
}
```

Or via URL:
```python
{
    "type": "image_url",
    "image_url": {
        "url": "https://example.com/image.png",
        "detail": "auto"
    }
}
```

### Best Practices for OpenAI

1. Use vision-capable models (gpt-4o, o1)
2. Consider the dual text+image token cost per page
3. For high-res images, keep short side <768px, long side <2000px
4. Use Files API for documents you'll reference multiple times

---

## Gemini (Google)

### How PDFs Are Processed

Gemini uses native vision to understand entire document contexts. With Gemini 3+:
1. **Native text extraction**: Text embedded in PDFs is extracted separately
2. **Visual processing**: Each page is also processed as an image
3. **Key benefit**: Native text tokens are FREE (not charged)

### Submission Methods

**1. Inline Data** (simplest for small files)
```python
{
    "inlineData": {
        "mimeType": "application/pdf",
        "data": "<base64_encoded_pdf>"
    }
}
```

**2. Files API** (for larger files or reuse)
```python
# Upload
file = genai.upload_file("paper.pdf", mime_type="application/pdf")

# Reference
{
    "file_data": {
        "file_uri": file.uri,
        "mime_type": "application/pdf"
    }
}
```

**3. URL Upload** (via Files API)
```python
# Fetch from URL and upload
file = genai.upload_file_from_url("https://example.com/paper.pdf")
```

### Token Costs

- **Native text**: FREE (not charged for extracted native text)
- **Image tokens**: ~258 tokens per page (counted under IMAGE modality)
- **Resolution-dependent**: Higher resolution = more tokens

### Limits

- Maximum file size: 50MB (100MB for inline base64 in some cases)
- Maximum pages: 1000 per request
- Files API expiry: 48 hours

### Key Features

- **Resolution Control** (Gemini 3+): Set `media_resolution` to `low`, `medium`, or `high` per individual media part
- **Free native text**: Extracted text doesn't count against token usage
- **Largest page count**: 1000 pages vs 100 for Claude

### Images in HTML/Webpages

Use inlineData:
```python
{
    "inlineData": {
        "mimeType": "image/png",  # or image/jpeg, etc.
        "data": "<base64_encoded_image>"
    }
}
```

Or via Files API:
```python
{
    "file_data": {
        "file_uri": uploaded_image.uri,
        "mime_type": "image/png"
    }
}
```

### Best Practices for Gemini

1. Ensure correct page orientation before uploading
2. Avoid blurry or low-quality pages
3. Use Files API for documents >50MB or multi-turn conversations
4. Leverage `media_resolution` parameter to control quality/cost tradeoff
5. Place text prompts after single-page documents
6. Take advantage of free native text extraction

---

## AIRA Implementation

AIRA implements a provider adapter pattern with automatic provider detection based on model name. The implementation can be found in `aira/providers/`.

### Content Types

AIRA uses provider-agnostic content types (`aira/content/types.py`):
- `TextContent` - Plain text from HTML pages
- `PDFContent` - PDF documents (with optional source URL)
- `ImageContent` - Images extracted from HTML pages

### Provider-Specific Formatting

Each provider has a `format_content()` method that converts `ParsedSource` to the appropriate API format:

**Claude** (`aira/providers/claude.py`):
- PDFs with URL: Uses `document` type with `url` source
- PDFs without URL: Uses `document` type with `base64` source
- Images: Uses `image` type with `base64` source

**OpenAI** (`aira/providers/openai.py`):
- PDFs: Uses `file` type with `file_data` as data URL
- Images: Uses `image_url` type with `detail: "auto"`

**Gemini** (`aira/providers/gemini.py`):
- Uses the `google-genai` SDK with `types.Part.from_bytes()` for both PDFs and images

### Auto-Detection

Provider is automatically detected from model name patterns:
- `claude-*` → Claude provider
- `gpt-*`, `o1-*`, `o3-*` → OpenAI provider
- `gemini-*` → Gemini provider

---

## Cost Comparison (Approximate)

For a typical 10-page academic paper with some figures:

| Provider | Text Tokens | Image Tokens | Total | Notes |
|----------|-------------|--------------|-------|-------|
| Claude | ~15,000 | ~15,000 | ~30,000 | Text + image per page |
| OpenAI | ~15,000 | ~8,500 | ~23,500 | 85 tokens/page (low-res) |
| Gemini | FREE | ~2,580 | ~2,580 | Native text free, 258/page |

**Note**: Gemini is significantly cheaper for text-heavy documents due to free native text extraction.

---

## Sources

- [Anthropic PDF Support Documentation](https://docs.anthropic.com/en/docs/build-with-claude/pdf-support)
- [OpenAI File Inputs Guide](https://platform.openai.com/docs/guides/pdf-files)
- [Gemini Document Processing](https://ai.google.dev/gemini-api/docs/document-processing)
- [OpenAI Direct PDF Announcement](https://community.openai.com/t/direct-pdf-file-input-now-supported-in-the-api/1146647)
- [Gemini File Input Methods](https://ai.google.dev/gemini-api/docs/file-input-methods)
