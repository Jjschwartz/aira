import json
import re
from datetime import datetime
from pathlib import Path
from typing import Optional

import anthropic
import click
from pydantic import BaseModel, Field

from aira.utils import read_pdf, read_pdf_from_url


@click.command()
@click.option(
    "-f",
    "--file-path",
    type=click.Path(
        exists=True,
        file_okay=True,
        dir_okay=False,
        readable=True,
        path_type=Path,
    ),
    default=None,
    help="Path to a local file",
)
@click.option(
    "-u",
    "--url",
    type=click.STRING,
    default=None,
    help="URL of a file to download",
)
@click.option(
    "-m",
    "--model-name",
    type=click.STRING,
    default="claude-3-5-sonnet-20240620",
    show_default=True,
)
@click.option("-mm", "--multi-modal", is_flag=True)
@click.option(
    "-o",
    "--output-dir",
    type=click.Path(
        exists=False,
        file_okay=False,
        dir_okay=True,
        path_type=Path,
    ),
    default=None,
    show_default=True,
)
def summarize(
    file_path: Path | None,
    url: Path | None,
    model_name: str,
    multi_modal: bool,
    output_dir: Path | None,
):
    """Summarize an article."""
    if multi_modal:
        raise NotImplementedError()

    assert bool(file_path) ^ bool(url), (
        "Should provide either --file-path or --url, not both."
    )

    if file_path:
        click.echo(f"Summarizing file '{file_path}'")
        article_pages = read_pdf(file_path)
    elif url:
        click.echo(f"Summarizing file at url '{url}'")
        article_pages = read_pdf_from_url(url)
    else:
        # This shouldn't be hit, but keeping here to satisfy type checker
        raise AssertionError("Should provide either --file-path or --url, not both.")

    summary = summarize_text(article_pages, model_name=model_name)

    if url:
        summary.paper_url = url

    if output_dir:
        output_file_name = summary.author_year_title.replace(":", " -").replace(
            "  ", " "
        )
        output_path = Path(output_dir) / f"{output_file_name}.md"
        click.echo(f"Writing summary to '{output_path}'")
        output_path.write_text(summary.to_obsidian_markdown())


def get_summarize_prompt_template() -> str:
    """Generate the prompt template with JSON schema."""
    schema = ArticleSummary.model_json_schema()
    
    return f"""Here is an academic paper: <paper>{{TEXT}}</paper>

Please extract the following information from the paper and return it as a JSON object in ```json blocks.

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
# 2. Write the Methods section as a recipe from the Moosewood Cookbook. (In <moosewood_methods> tags.)
# 3. Compose a short poem epistolizing the results in the style of Homer. (In <homer_results> tags.)


class ArticleSummary(BaseModel):
    title: Optional[str] = Field(
        None, description="The title of the paper or article"
    )
    author: Optional[str] = Field(
        None, description="Comma-separated list of authors"
    )
    year: Optional[str] = Field(
        None, description="Year of publication"
    )
    summary: str = Field(
        ..., description="Summary of the paper at a kindergarten reading level"
    )
    paper_url: Optional[str] = Field(
        None, description="URL link to the original paper or blog"
    )
    date_added: str = Field(
        default_factory=lambda: datetime.now().strftime("%Y-%m-%d"),
        description="Date when the summary was added by AIRA"
    )
    tags: Optional[list[str]] = Field(
        None, description="List of tags for the paper"
    )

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


def summarize_text(article_pages: list[str], model_name: str) -> ArticleSummary:
    """Summarize in text-only mode."""
    number_of_pages = len(article_pages)
    click.echo(f"Number of pages: {number_of_pages}")
    article_text = "".join(article_pages)
    click.echo("#" * 40)
    click.echo("ARTICLE")
    click.echo("#" * 40)
    click.echo(article_text[:500])

    prompt = get_summarize_prompt_template().replace("{TEXT}", article_text)

    client = anthropic.Anthropic()
    completion = get_completion(client, prompt=prompt, model_name=model_name)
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


def get_completion(client: anthropic.Anthropic, prompt: str, model_name: str) -> str:
    return (
        client.messages.create(
            model=model_name,
            max_tokens=2048,
            messages=[{"role": "user", "content": prompt}],
        )
        .content[0]
        .text
    )


def parse_json_from_completion(completion: str) -> str:
    """Extract JSON from ```json blocks in the completion."""
    json_pattern = r'```json\s*(.*?)\s*```'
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
        raise ValueError(
            f"Parsing error: {e}\nFull completion: {completion}"
        )
