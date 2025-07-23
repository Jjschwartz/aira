"""Core ingestion functions for processing various source types."""

import json
import time
from datetime import datetime

import click

from aira.config import config
from aira.export import format_title, format_to_markdown
from aira.llm import get_completion, parse_completion_with_schema
from aira.source_handlers import get_source_type, parse_source
from aira.types import Article, ContentT

# TODO: add extraction of other urls from the paper (e.g. code, website, model weights, etc)


def ingest_source(
    source: str,
    overwrite_existing: bool = False,
) -> None:
    """Ingest content from a source.

    This is the main entry point for ingesting content from various sources.
    It will read the content from the source, extract all article information
    (metadata, summary, and tags), and write to a file.

    Args:
        source: The source to ingest (URL or file path)
        overwrite_existing: Whether to overwrite existing files

    Raises:
        ValueError: If source type cannot be determined or handled
        RuntimeError: If processing fails
    """
    time_start = time.time()
    click.echo(f"Ingesting content from source: {source}")
    source_content = parse_source(source)

    click.echo("Extracting article information (metadata, summary, tags)...")
    article = process_content(source, source_content)

    # Add the read-later tag to the generated tags
    final_tags = [config.read_later_tag] + article.tags
    article.tags = final_tags

    click.secho(f"Successfully extracted article: {article.title}", fg="green")

    formatted_title = format_title(article.title)
    output_path = config.output_directory / f"{formatted_title}.md"
    if output_path.exists() and not overwrite_existing:
        click.secho(
            f"File already exists: {output_path}. Skipping... (use --overwrite to overwrite)",
            fg="yellow",
        )
        return

    click.echo("Generating markdown output...")
    md_output = format_to_markdown(article)

    click.echo(f"Writing markdown output to file to '{output_path}'")
    output_path.write_text(md_output)

    time_taken = time.time() - time_start
    click.secho(f"Successfully ingested {source=} in {time_taken:.2f}s", fg="green")


def get_extract_article_prompt_template() -> str:
    """Generate the unified prompt template for extracting metadata, summary, and tags."""
    schema = Article.model_json_schema()

    return f"""Please extract the following information from the provided content and return it as a JSON object in ```json blocks.

Requirements:
1. Title: Use Camel case for the title, with capitals used for first letter of most words, except acronyms where full caps is used.
2. Author: Comma-separated list of authors
3. Year: Year of publication  
4. Summary: Summarize the content at a kindergarten reading level
5. Tags: Select relevant tags from the provided list to categorize this content
6. Do not fill in paper_url or date_added fields - these will be handled separately

Tag selection guidelines:
Please select from the following list of tags:
{config.valid_tags}

- Please select at least 3 tags and at most 5 tags, noting that selecting both the top level tag and a nested tag is redundant 
(e.g. "ai" and "ai/company/google" are redundant, as "ai" is already part of the nested tag).
- You may add new tags if you think the existing tags do not cover the content, but make sure to be very specific, and ideally use nested tags if applicable.

Tag formatting instructions:
- Use lowercase for tags, e.g. using "ai" instead of "AI", "llm" instead of "LLM", etc.
- Use hyphens for tags with multiple words, e.g. "ai-agent" instead of "AI Agent" and "machine-learning" instead of "Machine Learning"
- Always prefer the acronym for tags where there is a common acronym, e.g. "llm" instead of "large language model", "ai" instead of "artificial intelligence", etc.
- Use nested tags for more specific categorization, e.g. "ai/company/google" instead of "google", "llm/post-training" instead of "post-training", etc.

Expected JSON schema:
{json.dumps(schema, indent=2)}

Please return your response in the following format:
```json
{{
  "title": "Paper Title Here",
  "author": "First Author, Second Author",
  "year": "2024",
  "summary": "Easy to understand summary here",
  "tags": ["ai", "ai/company/google", "llm/post-training"]
}}
```
"""


def process_content(source: str, source_content: ContentT) -> Article:
    """Process source.

    Args:
        source: The source URL or file path
        source_content: The normalized content from parse_source

    Returns:
        Article object with all fields populated
    """
    prompt = get_extract_article_prompt_template()
    completion = get_completion(source_content=source_content, prompt=prompt)

    article = parse_completion_with_schema(completion, Article)

    date_added = datetime.now().strftime("%Y-%m-%d")
    source_type = get_source_type(source)

    if source_type == "url":
        paper_url = source
    else:
        paper_url = None

    return Article(
        title=article.title,
        author=article.author,
        year=article.year,
        paper_url=paper_url,
        date_added=date_added,
        summary=article.summary,
        tags=article.tags,
    )
