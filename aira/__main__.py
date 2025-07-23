"""CLI entry point for AIRA - AI Research Assistant."""

import click

from aira.chat import chat_source
from aira.ingest import ingest_source


@click.group()
def cli():
    """AIRA - AI Research Assistant.

    A CLI tool for summarizing academic papers and research articles.
    """
    pass


@cli.command()
@click.argument("source")
@click.option("--overwrite", is_flag=True, help="Overwrite existing file")
def ingest(source: str, overwrite: bool):
    """Ingest and parse content from URL or local file path.

    This command extracts metadata, generates a summary, and tags the content
    in a single operation for efficient processing.
    """
    try:
        ingest_source(source, overwrite_existing=overwrite)
    except (ValueError, RuntimeError) as e:
        click.echo(f"Error ingesting source: {e}")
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
