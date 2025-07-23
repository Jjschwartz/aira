"""Core tagging functions for generating tags from articles."""

import json

import click

from aira.config import config
from aira.llm import get_completion, parse_completion_with_schema
from aira.source_handlers import parse_source
from aira.types import ArticleTags, ContentT

# TODO: add extraction of tags and compile existing tags
#   (write a script to get tags from vault? maybe obsidian stores them somewhere already?)


def tag_source(source: str) -> None:
    """Tag a source.

    Args:
        source: The source to tag
    """
    source_content = parse_source(source)
    tags = tag_content(source_content)
    click.echo(f"Tags: {tags}")


def tag_content(source_content: ContentT) -> ArticleTags:
    """Generate relevant tags for content.

    This function will analyze the content and generate relevant tags
    that can be used for categorization and organization.

    Args:
        source_content: Normalized content from ingestion

    Returns:
        List of generated tags
    """
    click.echo(f"Tagging content of type: {source_content.get('type', 'unknown')}")
    prompt = get_tag_prompt_template()
    completion = get_completion(source_content=source_content, prompt=prompt)
    tags = parse_completion_with_schema(completion, ArticleTags)
    click.echo(f"Generated tags: {tags}")
    return tags


def get_tag_prompt_template() -> str:
    """Generate the prompt template for tag extraction."""
    schema = ArticleTags.model_json_schema()

    return f"""Please analyze the provided content and select relevant tags that would help categorize and organize this research paper, blog post or article.

Please select from the following list of tags:
{config.valid_tags}

- Please select at least 3 tags and at most 5 tags, noting that selecting both the top level tag and a nested tag is redundant 
(e.g. "ai" and "ai/company/google" are redundant, as "ai" is already part of the nested tag).
- You may add new tags if you think the existing tags do not cover the content, but make sure to be very specific, and ideally use nested tags if applicable.

Formatting instructions:
- Use lowercase for tags, e.g. using "ai" instead of "AI", "llm" instead of "LLM", etc.
- Use hyphens for tags with multiple words, e.g. "ai-agent" instead of "AI Agent" and "machine-learning" instead of "Machine Learning"
- Always prefer the acronym for tags where there is a common acronym, e.g. "llm" instead of "large language model", "ai" instead of "artificial intelligence", etc.
- Use nested tags for more specific categorization, e.g. "ai/company/google" instead of "google", "llm/post-training" instead of "post-training", etc.

Expected JSON schema:
{json.dumps(schema, indent=2)}

Please return your response in the following format:
```json
{{
  "tags": ["ai", "ai/company/google", "llm/post-training"]
}}
"""
