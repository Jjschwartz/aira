import json
import re
from datetime import datetime
from typing import Optional

import anthropic
import click
from pydantic import BaseModel, Field

from aira.config import config
from aira.source_handlers import ContentT, parse_source

# TODO: handle case where source already processed
# TODO: add nice formatting of paper links using [title](url)
# TODO: add extraction of other urls from the paper (e.g. code, website, model weights, etc)
# TODO: add extraction of tags and compile existing tags
#   (write a script to get tags from vault? maybe obsidian stores them somewhere already?)
# TODO: handle transient anthropic API errors


@click.command()
@click.argument("source")
def summarize(source: str):
    """Summarize an article from URL or local file path."""
    click.echo(f"Summarizing from source: {source}")

    # Parse source into normalized format
    try:
        source_content = parse_source(source)
    except (ValueError, RuntimeError) as e:
        click.echo(f"Error processing source: {e}")
        raise click.ClickException(str(e))

    # Ensure output directory exists
    config.output_directory.mkdir(parents=True, exist_ok=True)

    summary = summarize_content(source_content, model_name=config.model_name)

    # Set paper URL if the source was a URL
    if source.startswith(("http://", "https://")):
        summary.paper_url = source

    # Auto-save to configured directory
    output_file_name = summary.author_year_title.replace(":", " -").replace("  ", " ")
    output_path = config.output_directory / f"{output_file_name}.md"
    click.echo(f"Writing summary to: {output_path}")
    output_path.write_text(summary.to_obsidian_markdown())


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


class ArticleSummary(BaseModel):
    title: Optional[str] = Field(None, description="The title of the paper or article")
    author: Optional[str] = Field(None, description="Comma-separated list of authors")
    year: Optional[str] = Field(None, description="Year of publication")
    summary: str = Field(
        ..., description="Summary of the paper at a kindergarten reading level"
    )
    paper_url: Optional[str] = Field(
        None, description="URL link to the original paper or blog"
    )
    date_added: str = Field(
        default_factory=lambda: datetime.now().strftime("%Y-%m-%d"),
        description="Date when the summary was added by AIRA",
    )
    tags: Optional[list[str]] = Field(None, description="List of tags for the paper")

    @property
    def author_year_title(self) -> str:
        author = ""
        if self.author:
            all_authors = self.author.split(",")
            author = all_authors[0].split(" ")[-1]
            if len(all_authors) > 1:
                author += " et al"
        year = f"({self.year})" if self.year else ""
        title = self.title or ""
        return f"{author} {year} {title}"

    def to_string(self) -> str:
        return f"""Title: {self.title}
Author: {self.author}
Year: {self.year}
Date Added: {self.date_added}
Paper URL: {self.paper_url}

Summary: {self.summary}
"""

    def to_markdown(self) -> str:
        return f"""{self.author_year_title}

## Summary

{self.summary}
"""

    def to_obsidian_markdown(self) -> str:
        output = ["\n"]
        output.append(f"[[{self.date_added}]]")

        if self.paper_url:
            output.append(f"\n{self.paper_url}")

        if self.tags:
            tag_line = " #".join(self.tags)
            output.append(f"\n{tag_line}")

        output.append("\n## Summary\n")
        output.append(self.summary)
        return "\n".join(output)


def summarize_content(source_content: dict, model_name: str) -> ArticleSummary:
    """Summarize content from a normalized source."""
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
    # Construct the message content with source content and prompt
    content = [source_content, {"type": "text", "text": prompt}]

    response = client.messages.create(
        model=model_name,
        max_tokens=config.max_tokens,
        messages=[{"role": "user", "content": content}],
    )
    return response.content[0].text


def parse_json_from_completion(completion: str) -> str:
    """Extract JSON from ```json blocks in the completion."""
    json_pattern = r"```json\s*(.*?)\s*```"
    matches = re.findall(json_pattern, completion, re.DOTALL)

    if not matches:
        raise ValueError(
            f"Unable to find JSON block in completion. Expected ```json blocks.\nFull completion={completion}."
        )

    return matches[0].strip()


def parse_summary_completion(completion: str) -> ArticleSummary:
    """Parse the LLM completion to extract ArticleSummary."""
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
