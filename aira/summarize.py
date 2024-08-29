from pathlib import Path

import anthropic
import click
from pypdf import PdfReader

SUMMARIZE_PROMPT_TEMPLATE = """Here is an academic paper: <paper>{TEXT}</paper>

Please do the following:
1. Give the title of the paper in <paper_title> tags.
2. Give a comma separated list of the paper's authors in <paper_author> tags.
3. Give the year of publication in <paper_year> tags.
4. Summarize the abstract at a kindergarten reading level. (In <kindergarten_abstract> tags.)
"""
# 2. Write the Methods section as a recipe from the Moosewood Cookbook. (In <moosewood_methods> tags.)
# 3. Compose a short poem epistolizing the results in the style of Homer. (In <homer_results> tags.)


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
