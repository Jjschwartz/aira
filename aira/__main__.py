"""CLI entry point for AIRA - AI Research Assistant."""

import concurrent.futures
from pathlib import Path
from typing import List, Tuple

import click

from aira.chat import chat_source
from aira.ingest import ingest_source
from aira.server.config import server_config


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


def _ingest_single_source(source: str, overwrite: bool) -> Tuple[str, bool, str]:
    """Ingest a single source and return results.

    Returns:
        Tuple of (source, success, error_message)
    """
    try:
        ingest_source(source, overwrite_existing=overwrite)
        return (source, True, "")
    except Exception as e:
        return (source, False, str(e))


@cli.command("batch-ingest")
@click.argument("sources_file", type=click.Path(exists=True, path_type=Path))
@click.option("--overwrite", is_flag=True, help="Overwrite existing files")
@click.option(
    "--max-workers", default=4, help="Maximum number of parallel workers", type=int
)
def batch_ingest(sources_file: Path, overwrite: bool, max_workers: int):
    """Batch ingest sources from a newline-separated file.

    Each line in the file should contain a single source (URL or file path).
    Empty lines and lines starting with # are ignored.
    """
    # Read and parse sources file
    try:
        sources_content = sources_file.read_text().strip()
        sources = [
            line.strip()
            for line in sources_content.splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
    except Exception as e:
        click.echo(f"Error reading sources file: {e}")
        raise click.ClickException(str(e))

    if not sources:
        click.echo("No sources found in the file.")
        return

    click.echo(f"Found {len(sources)} sources to process with {max_workers} workers")

    # Process sources in parallel
    results: List[Tuple[str, bool, str]] = []
    successful = 0
    failed = 0

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit all tasks
        future_to_source = {
            executor.submit(_ingest_single_source, source, overwrite): source
            for source in sources
        }

        # Process completed tasks
        for future in concurrent.futures.as_completed(future_to_source):
            source, success, error = future.result()
            results.append((source, success, error))

            if success:
                successful += 1
                click.secho(f"✓ Successfully ingested: {source}", fg="green")
            else:
                failed += 1
                click.secho(f"✗ Failed to ingest: {source}", fg="red")

    # Summary report
    click.echo("\n" + "=" * 60)
    click.echo("BATCH INGEST SUMMARY")
    click.echo("=" * 60)
    click.secho(f"Total sources: {len(sources)}", fg="blue")
    click.secho(f"Successful: {successful}", fg="green")
    click.secho(f"Failed: {failed}", fg="red" if failed > 0 else "green")

    # Report failed sources with errors
    if failed > 0:
        click.echo("\nFAILED SOURCES:")
        click.echo("-" * 40)
        for source, success, error in results:
            if not success:
                click.echo(f"Source: {source}")
                click.echo(f"Error:  {error}")
                click.echo("-" * 40)


@cli.command()
@click.option("--host", default=None, help="Host to bind to")
@click.option("--port", default=None, type=int, help="Port to bind to")
@click.option("--reload", is_flag=True, help="Enable auto-reload for development")
def server(host: str | None, port: int | None, reload: bool):
    """Start the AIRA server.

    This runs the FastAPI server for handling paper ingestion requests
    from the browser extension and other clients.
    """
    import uvicorn

    final_host = host or server_config.host
    final_port = port or server_config.port

    click.echo(f"Starting AIRA server on {final_host}:{final_port}")
    click.echo(f"Vault path: {server_config.vault_path}")
    click.echo(f"Database: {server_config.database_path}")

    uvicorn.run(
        "aira.server.app:app",
        host=final_host,
        port=final_port,
        reload=reload,
    )


if __name__ == "__main__":
    cli()
