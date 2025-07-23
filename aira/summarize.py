"""Core summarization functions for generating AI summaries of articles."""

import json

import click

from aira.llm import get_completion, parse_completion_with_schema
from aira.source_handlers import parse_source
from aira.types import ArticleSummary, ContentT


def summarize_source(source: str) -> None:
    """Summarize a source.

    Args:
        source: The source to summarize
    """
    source_content = parse_source(source)
    summary = summarize_content(source_content)
    click.echo(f"Summary: {summary}")


def summarize_content(source_content: ContentT) -> ArticleSummary:
    """Summarize content from a normalized source.

    Args:
        source_content: Normalized content from ingestion

    Returns:
        ArticleSummary object with extracted information

    Raises:
        ValueError: If parsing the AI response fails
    """
    click.echo(f"Summarizing content type: {source_content.get('type', 'unknown')}")
    prompt = get_summarize_prompt_template()
    completion = get_completion(source_content=source_content, prompt=prompt)
    article_summary = parse_completion_with_schema(completion, ArticleSummary)
    click.secho("Summary successfully generated", fg="green")
    return article_summary


def get_summarize_prompt_template() -> str:
    """Generate the prompt template with JSON schema."""
    schema = ArticleSummary.model_json_schema()

    return f"""Please extract the following information from the provided content and return it as a JSON object in ```json blocks.

Requirements:
1. Title: Use Camel case for the title, with capitals used for first letter of most words, except acronyms where full caps is used.
2. Author: Comma-separated list of authors
3. Year: Year of publication  
4. Summary: Summarize the abstract at a kindergarten reading level
5. Do not fill in paper_url or date_added fields - these will be handled separately

Expected JSON schema:
{json.dumps(schema, indent=2)}

Please return your response in the following format:
```json
{{
  "summary": "Easy to understand summary here"
}}
```
"""
