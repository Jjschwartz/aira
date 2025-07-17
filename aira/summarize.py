import dataclasses
from datetime import datetime
from pathlib import Path

import anthropic
import click

from aira.utils import parse_completion_tag, read_pdf, read_pdf_from_url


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
        summary.url = url

    if output_dir:
        output_file_name = summary.author_year_title.replace(":", " -").replace(
            "  ", " "
        )
        output_path = Path(output_dir) / f"{output_file_name}.md"
        click.echo(f"Writing summary to '{output_path}'")
        output_path.write_text(summary.to_obsidian_markdown())


PAPER_TITLE_TAG = "paper_title"
PAPER_YEAR_TAG = "paper_year"
PAPER_AUTHOR_TAG = "paper_author"
PAPER_SUMMARY_TAG = "paper_summary"

SUMMARIZE_PROMPT_TEMPLATE = f"""Here is an academic paper: <paper>{{TEXT}}</paper>

Please do the following:
1. Give the title of the paper in <{PAPER_TITLE_TAG}> tags (Use Camel case for the title, with capitals used for first letter of most words, except acronyms where full caps is used.).
2. Give a comma separated list of the paper's authors in <{PAPER_AUTHOR_TAG}> tags.
3. Give the year of publication in <{PAPER_YEAR_TAG}> tags.
4. Summarize the abstract at a kindergarten reading level, in <{PAPER_SUMMARY_TAG}> tags.
"""
# 2. Write the Methods section as a recipe from the Moosewood Cookbook. (In <moosewood_methods> tags.)
# 3. Compose a short poem epistolizing the results in the style of Homer. (In <homer_results> tags.)


@dataclasses.dataclass
class ArticleSummary:
    title: str | None
    author: str | None
    year: str | None
    summary: str
    url: str | None = None
    tags: list[str] | None = None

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

Summary: {self.summary}
"""

    def to_markdown(self) -> str:
        return f"""{self.author_year_title}

## Summary

{self.summary}
"""

    def to_obsidian_markdown(self) -> str:
        output = ["\n"]
        current_date = datetime.now().strftime("%Y-%m-%d")
        output.append(f"[[{current_date}]]")

        if self.url:
            output.append(f"\n{self.url}")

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

    prompt = SUMMARIZE_PROMPT_TEMPLATE.replace("{TEXT}", article_text)

    client = anthropic.Anthropic()
    completion = get_completion(client, prompt=prompt, model_name=model_name)
    click.echo("\n\n")
    click.echo("#" * 40)
    click.echo(f"SUMMARY from {model_name}")
    click.echo("#" * 40)
    click.echo(completion)

    article_summary = parse_summary_completion(completion)
    click.echo("\n\n")
    click.echo("#" * 40)
    click.echo(f"PARSED SUMMARY from {model_name}")
    click.echo("#" * 40)
    click.echo(article_summary.to_string())

    return article_summary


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


def parse_summary_completion(completion: str) -> ArticleSummary:
    matches = parse_completion_tag(completion, PAPER_SUMMARY_TAG)
    if not matches:
        raise ValueError(
            f"Unable to parse summary from completion. Something was wrong with <{PAPER_SUMMARY_TAG}> tags.\nFull completion={completion}."
        )
    paper_summary = matches[0].strip()

    matches = parse_completion_tag(completion, PAPER_TITLE_TAG)
    paper_title = matches[0].strip() if matches else None

    matches = parse_completion_tag(completion, PAPER_AUTHOR_TAG)
    paper_author = matches[0].strip() if matches else None

    matches = parse_completion_tag(completion, PAPER_YEAR_TAG)
    paper_year = matches[0].strip() if matches else None

    return ArticleSummary(
        title=paper_title, author=paper_author, year=paper_year, summary=paper_summary
    )
