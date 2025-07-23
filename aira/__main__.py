"""CLI entry point for AIRA - AI Research Assistant."""

import click

from aira.chat import chat_source
from aira.ingest import ingest_source
from aira.summarize import summarize_source
from aira.tag import tag_source


@click.group()
def cli():
    """AIRA - AI Research Assistant.

    A CLI tool for summarizing academic papers and research articles.
    """
    pass


@cli.command()
@click.argument("source")
@click.option("--summarize", is_flag=True, help="Summarize the content")
@click.option("--tag", is_flag=True, help="Tag the content")
@click.option("--overwrite", is_flag=True, help="Overwrite existing file")
def ingest(source: str, summarize: bool, tag: bool, overwrite: bool):
    """Ingest and parse content from URL or local file path."""
    try:
        ingest_source(source, summarize, tag, overwrite)
    except (ValueError, RuntimeError) as e:
        click.echo(f"Error ingesting source: {e}")
        raise click.ClickException(str(e))


@cli.command()
@click.argument("source")
def summarize(source: str):
    """Summarize an article from URL or local file path."""
    click.echo(f"Summarizing from source: {source}")
    try:
        summarize_source(source)
    except (ValueError, RuntimeError) as e:
        click.echo(f"Error summarizing source: {e}")
        raise click.ClickException(str(e))


@cli.command()
@click.argument("source")
def tag(source: str):
    """Generate tags for an article from URL or local file path."""
    click.echo(f"Generating tags for source: {source}")
    try:
        tag_source(source)
    except (ValueError, RuntimeError) as e:
        click.echo(f"Error tagging source: {e}")
        raise click.ClickException(str(e))


@cli.command()
@click.argument("source")
def chat(source: str):
    """Start interactive chat mode for discussing an article."""
    click.echo(f"Starting chat mode for source: {source}")
    try:
        chat_source(source)
    except (ValueError, RuntimeError) as e:
        click.echo(f"Error starting chat: {e}")
        raise click.ClickException(str(e))


if __name__ == "__main__":
    cli()
