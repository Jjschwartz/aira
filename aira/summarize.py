import dataclasses
from pathlib import Path

import anthropic
import click
from pypdf import PdfReader

from aira.utils import parse_completion_tag

PAPER_TITLE_TAG = "paper_title"
PAPER_YEAR_TAG = "paper_year"
PAPER_AUTHOR_TAG = "paper_author"
PAPER_SUMMARY_TAG = "paper_summary"

SUMMARIZE_PROMPT_TEMPLATE = f"""Here is an academic paper: <paper>{{TEXT}}</paper>

Please do the following:
1. Give the title of the paper in <{PAPER_TITLE_TAG}> tags.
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

    @property
    def author_year_title(self) -> str:
        first_author = ""
        if self.author:
            first_author = self.author.split(",")[0].split(" ")[-1]
        year = f"({self.year})" if self.year else ""
        title = self.title or ""
        return f"{first_author} {year} {title}"

    def to_string(self) -> str:
        return f"""Title: {self.title}
Author: {self.author}
Year: {self.year}

Summary: {self.summary}
"""


@click.command()
@click.argument(
    "article-path",
    type=click.Path(
        exists=True,
        file_okay=True,
        readable=True,
        dir_okay=False,
        path_type=Path,
    ),
)
@click.option(
    "-m", "--model-name", type=click.STRING, default="claude-3-5-sonnet-20240620"
)
@click.option("-mm", "--multi-modal", is_flag=True)
def summarize(article_path: Path, model_name: str, multi_modal: bool):
    """Summarize an article."""
    if multi_modal:
        raise NotImplementedError()
    else:
        summarize_text(article_path=article_path, model_name=model_name)


def summarize_text(article_path: Path, model_name: str):
    """Summarize in text-only mode."""
    click.echo(f"Summarizing '{article_path}'")
    reader = PdfReader(article_path)

    number_of_pages = len(reader.pages)
    click.echo(f"Number of pages: {number_of_pages}")
    article_text = "".join(page.extract_text() for page in reader.pages)
    click.echo("#" * 40)
    click.echo("ARTICLE")
    click.echo("#" * 40)
    click.echo(article_text[:200])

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
