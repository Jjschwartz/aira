"""CLI entry point for AIRA - AI Research Assistant."""

import click

from aira.config import config
from aira.ingest import ingest_source
from aira.summarize import summarize_content


@click.group()
def cli():
    """AIRA - AI Research Assistant.
    
    A CLI tool for summarizing academic papers and research articles.
    """
    pass


@cli.command()
@click.argument("source")
def summarize(source: str):
    """Summarize an article from URL or local file path."""
    click.echo(f"Summarizing from source: {source}")

    # Parse source into normalized format
    try:
        source_content = ingest_source(source)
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


@cli.command()
@click.argument("source")
def ingest(source: str):
    """Ingest and parse content from URL or local file path."""
    click.echo(f"Ingesting content from source: {source}")
    
    try:
        source_content = ingest_source(source)
        click.echo(f"Successfully ingested content of type: {source_content.get('type', 'unknown')}")
        
        # Show preview
        if source_content.get("type") == "text":
            preview_text = source_content.get("text", "")[:500]
            click.echo(f"Text preview: {preview_text}...")
        elif source_content.get("type") == "document":
            source_info = source_content.get("source", {})
            click.echo(f"Document source: {source_info.get('type', 'unknown')}")
            if source_info.get("type") == "url":
                click.echo(f"URL: {source_info.get('url', 'unknown')}")
    except (ValueError, RuntimeError) as e:
        click.echo(f"Error ingesting source: {e}")
        raise click.ClickException(str(e))


@cli.command()
@click.argument("source")  
def tag(source: str):
    """Generate tags for an article from URL or local file path."""
    click.echo(f"Generating tags for source: {source}")
    click.echo("Tag generation is not yet implemented.")
    # TODO: Implement tag generation functionality


@cli.command()
@click.argument("source")
def chat(source: str):
    """Start interactive chat mode for discussing an article."""
    click.echo(f"Starting chat mode for source: {source}")
    click.echo("Interactive chat mode is not yet implemented.")
    # TODO: Implement interactive chat functionality


if __name__ == "__main__":
    cli()