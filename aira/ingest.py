"""Core ingestion functions for processing various source types."""

import json
import time
from datetime import datetime

import click

from aira.config import config
from aira.export import format_to_markdown
from aira.llm import get_completion, parse_completion_with_schema
from aira.source_handlers import get_source_type, parse_source
from aira.summarize import summarize_content
from aira.tag import tag_content
from aira.types import ArticleMetadata, ArticleTags, ContentT

# TODO: add extraction of other urls from the paper (e.g. code, website, model weights, etc)


def ingest_source(
    source: str,
    summarize: bool = False,
    tag: bool = False,
    overwrite_existing: bool = False,
) -> None:
    """Ingest content from a source.

    This is the main entry point for ingesting content from various sources.
    It will read the content from the source, extract metadata, and then optionally
    summarize and tag the content, before writing to a file.

    Args:
        source: The source to ingest (URL or file path)

    Returns:
        Normalized content in LLM message block format

    Raises:
        ValueError: If source type cannot be determined or handled
        RuntimeError: If processing fails
    """
    time_start = time.time()
    click.echo(f"Ingesting content from source: {source}")
    source_content = parse_source(source)

    click.echo("Extracting metadata...")
    metadata = extract_metadata(source, source_content)
    click.secho(f"Successfully extracted metadata: {metadata}", fg="green")

    output_path = config.output_directory / f"{metadata.author_year_title}.md"
    if output_path.exists() and not overwrite_existing:
        click.secho(
            f"File already exists: {output_path}. Skipping... (use --overwrite to overwrite)",
            fg="yellow",
        )
        return

    if summarize:
        summary = summarize_content(source_content)
    else:
        summary = None

    tags_list = [config.read_later_tag]
    if tag:
        generated_tags = tag_content(source_content)
        tags_list.extend(generated_tags.tags)
    tags = ArticleTags(tags=tags_list)

    click.echo("Generating markdown output...")
    md_output = format_to_markdown(metadata, summary, tags)

    click.echo(f"Writing markdown output to file to '{output_path}'")
    output_path.write_text(md_output)

    time_taken = time.time() - time_start
    click.secho(f"Successfully ingested {source=} in {time_taken:.2f}s", fg="green")


def get_extract_metadata_prompt_template() -> str:
    """Generate the prompt template with JSON schema."""
    schema = ArticleMetadata.model_json_schema()

    return f"""Please extract the following information from the provided content and return it as a JSON object in ```json blocks.

Requirements:
1. Title: Use Camel case for the title, with capitals used for first letter of most words, except acronyms where full caps is used.
2. Author: Comma-separated list of authors
3. Year: Year of publication  
4. Do not fill in paper_url or date_added fields - these will be handled separately

Expected JSON schema:
{json.dumps(schema, indent=2)}

Please return your response in the following format:
```json
{{
  "title": "Paper Title Here",
  "author": "First Author, Second Author",
  "year": "2024",
}}
```
"""


def extract_metadata(source: str, source_content: ContentT) -> ArticleMetadata:
    """Extract metadata from ingested content.

    This function will extract basic metadata from the content such as
    content type, source information, etc.

    Args:
        source_content: The normalized content from ingest_source

    Returns:
        ArticleMetadata object
    """

    prompt = get_extract_metadata_prompt_template()
    completion = get_completion(source_content=source_content, prompt=prompt)

    metadata = parse_completion_with_schema(completion, ArticleMetadata)

    date_added = datetime.now().strftime("%Y-%m-%d")
    source_type = get_source_type(source)

    if source_type == "url":
        paper_url = source
    else:
        paper_url = None

    return ArticleMetadata(
        title=metadata.title,
        author=metadata.author,
        year=metadata.year,
        paper_url=paper_url,
        date_added=date_added,
    )
