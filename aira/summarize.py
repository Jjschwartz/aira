"""Core summarization functions for generating AI summaries of articles."""

import json
import re

import anthropic
import click

from aira.config import config
from aira.types import ArticleSummary, ContentT

# TODO: handle case where source already processed
# TODO: add nice formatting of paper links using [title](url)
# TODO: add extraction of other urls from the paper (e.g. code, website, model weights, etc)
# TODO: add extraction of tags and compile existing tags
#   (write a script to get tags from vault? maybe obsidian stores them somewhere already?)
# TODO: handle transient anthropic API errors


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
  "title": "Paper Title Here",
  "author": "First Author, Second Author",
  "year": "2024",
  "summary": "Easy to understand summary here"
}}
```
"""


def summarize_content(source_content: ContentT, model_name: str) -> ArticleSummary:
    """Summarize content from a normalized source.
    
    Args:
        source_content: Normalized content from ingestion
        model_name: Name of the AI model to use for summarization
        
    Returns:
        ArticleSummary object with extracted information
        
    Raises:
        ValueError: If parsing the AI response fails
    """
    click.echo("#" * 40)
    click.echo("SOURCE CONTENT")
    click.echo("#" * 40)
    click.echo(f"Content type: {source_content.get('type', 'unknown')}")

    # Show preview of content for debugging
    if source_content.get("type") == "text":
        preview_text = source_content.get("text", "")[:500]
        click.echo(f"Text preview: {preview_text}")
    elif source_content.get("type") == "document":
        source_info = source_content.get("source", {})
        click.echo(f"Document source: {source_info.get('type', 'unknown')}")
        if source_info.get("type") == "url":
            click.echo(f"URL: {source_info.get('url', 'unknown')}")

    prompt = get_summarize_prompt_template()

    client = anthropic.Anthropic()
    completion = get_completion(
        client, source_content=source_content, prompt=prompt, model_name=model_name
    )
    click.echo("\n\n")
    click.echo("#" * 40)
    click.echo(f"SUMMARY from {model_name}")
    click.echo("#" * 40)
    click.echo(completion)

    try:
        article_summary = parse_summary_completion(completion)
        click.echo("\n\n")
        click.echo("#" * 40)
        click.echo(f"PARSED SUMMARY from {model_name}")
        click.echo("#" * 40)
        click.echo(article_summary.to_string())
        return article_summary
    except ValueError as e:
        click.echo("\n\n")
        click.echo("#" * 40)
        click.echo("PARSING ERROR")
        click.echo("#" * 40)
        click.echo(f"Error: {e}")
        click.echo("\nRaw LLM Output:")
        click.echo(completion)
        raise


def get_completion(
    client: anthropic.Anthropic, source_content: ContentT, prompt: str, model_name: str
) -> str:
    """Get completion from AI model.
    
    Args:
        client: Anthropic client instance
        source_content: Normalized content to process
        prompt: Prompt template for the model
        model_name: Name of the model to use
        
    Returns:
        Raw completion text from the model
    """
    # Construct the message content with source content and prompt
    content = [source_content, {"type": "text", "text": prompt}]

    response = client.messages.create(
        model=model_name,
        max_tokens=config.max_tokens,
        messages=[{"role": "user", "content": content}],
    )
    return response.content[0].text


def parse_json_from_completion(completion: str) -> str:
    """Extract JSON from ```json blocks in the completion.
    
    Args:
        completion: Raw completion text from AI model
        
    Returns:
        Extracted JSON string
        
    Raises:
        ValueError: If no JSON blocks are found
    """
    json_pattern = r"```json\s*(.*?)\s*```"
    matches = re.findall(json_pattern, completion, re.DOTALL)

    if not matches:
        raise ValueError(
            f"Unable to find JSON block in completion. Expected ```json blocks.\nFull completion={completion}."
        )

    return matches[0].strip()


def parse_summary_completion(completion: str) -> ArticleSummary:
    """Parse the LLM completion to extract ArticleSummary.
    
    Args:
        completion: Raw completion text from AI model
        
    Returns:
        Parsed ArticleSummary object
        
    Raises:
        ValueError: If JSON parsing fails
    """
    json_str = ""
    try:
        # Extract JSON from ```json blocks
        json_str = parse_json_from_completion(completion)

        # Parse JSON and create ArticleSummary
        json_data = json.loads(json_str)
        return ArticleSummary(**json_data)

    except json.JSONDecodeError as e:
        raise ValueError(
            f"JSON parsing error: {e}\nRaw JSON: {json_str}\nFull completion: {completion}"
        )
    except Exception as e:
        raise ValueError(f"Parsing error: {e}\nFull completion: {completion}")


def generate_summary(source: str, output_path: str = None) -> ArticleSummary:
    """High-level function to generate summary from source.
    
    This function combines ingestion and summarization into a single call.
    
    Args:
        source: Source to summarize (URL or file path)
        output_path: Optional path to save the summary file
        
    Returns:
        Generated ArticleSummary
    """
    # Import here to avoid circular imports
    from aira.ingest import ingest_source
    
    # Ingest the source content
    source_content = ingest_source(source)
    
    # Generate summary
    summary = summarize_content(source_content, model_name=config.model_name)
    
    # Set paper URL if the source was a URL
    if source.startswith(("http://", "https://")):
        summary.paper_url = source
    
    # Optionally save to file
    if output_path:
        with open(output_path, 'w') as f:
            f.write(summary.to_obsidian_markdown())
    
    return summary