"""Background processing for paper ingestion."""

import asyncio
import logging
from datetime import datetime
from pathlib import Path

from aira.config import config
from aira.export import format_title, format_to_markdown
from aira.ingest import process_content
from aira.server.config import server_config
from aira.server.database import (
    QueueItem,
    QueueStatus,
    get_next_queued_item,
    update_queue_item,
)
from aira.source_handlers import parse_source
from aira.types import Article

logger = logging.getLogger(__name__)


class PaperProcessor:
    """Background processor for paper ingestion."""

    def __init__(self):
        self._running = False
        self._task: asyncio.Task | None = None

    async def start(self) -> None:
        """Start the background processor."""
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._process_loop())
        logger.info("Background processor started")

    async def stop(self) -> None:
        """Stop the background processor."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("Background processor stopped")

    async def _process_loop(self) -> None:
        """Main processing loop."""
        while self._running:
            try:
                item = get_next_queued_item()
                if item:
                    await self._process_item(item)
                else:
                    # No items to process, wait a bit
                    await asyncio.sleep(2)
            except Exception as e:
                logger.exception(f"Error in processing loop: {e}")
                await asyncio.sleep(5)

    async def _process_item(self, item: QueueItem) -> None:
        """Process a single queue item.

        Args:
            item: The queue item to process
        """
        logger.info(f"Processing item {item.id}: {item.url}")

        # Mark as processing
        update_queue_item(item.id, status=QueueStatus.PROCESSING)

        try:
            # Run the CPU-bound processing in a thread pool
            article, vault_path = await asyncio.get_event_loop().run_in_executor(
                None,
                self._process_paper,
                item,
            )

            # Mark as completed
            update_queue_item(
                item.id,
                status=QueueStatus.COMPLETED,
                title=article.author_year_title,
                vault_path=str(vault_path),
            )
            logger.info(f"Completed processing {item.id}: {article.author_year_title}")

            # Clean up uploaded file if this was a file upload
            self._cleanup_uploaded_file(item.url)

        except Exception as e:
            logger.exception(f"Failed to process {item.id}: {e}")
            update_queue_item(
                item.id,
                status=QueueStatus.FAILED,
                error=str(e),
            )

    def _process_paper(self, item: QueueItem) -> tuple[Article, Path]:
        """Process a paper synchronously.

        This runs in a thread pool to avoid blocking the event loop.

        Args:
            item: The queue item to process

        Returns:
            Tuple of (Article, vault_path)
        """
        # Parse the source content
        source_content = parse_source(item.url)

        # Process with LLM
        article = process_content(item.url, source_content)

        # Add read-later tag and any user-provided tags
        final_tags = [config.read_later_tag] + article.tags
        if item.initial_tags:
            # Add user tags, avoiding duplicates
            for tag in item.initial_tags:
                if tag not in final_tags:
                    final_tags.append(tag)
        article.tags = final_tags

        # Update date_added to now
        article.date_added = datetime.now().strftime("%Y-%m-%d")

        # Generate markdown
        md_output = format_to_markdown(article)

        # If user provided initial notes, append them
        if item.initial_notes:
            md_output += f"\n\n## Initial Notes\n\n{item.initial_notes}\n"

        # Write to vault
        formatted_title = format_title(article.author_year_title)
        vault_path = server_config.vault_path / f"{formatted_title}.md"

        # Ensure vault directory exists
        vault_path.parent.mkdir(parents=True, exist_ok=True)

        vault_path.write_text(md_output)

        return article, vault_path

    def _cleanup_uploaded_file(self, url: str) -> None:
        """Clean up an uploaded file after successful processing.

        Only deletes files that are in the uploads directory (i.e., files
        uploaded via the /ingest/file endpoint).

        Args:
            url: The URL/path of the processed item
        """
        file_path = Path(url)
        uploads_dir = server_config.uploads_path

        # Only delete if file is in the uploads directory
        try:
            if file_path.exists() and uploads_dir.exists():
                # Check if file is within uploads directory
                file_path.resolve().relative_to(uploads_dir.resolve())
                file_path.unlink()
                logger.info(f"Cleaned up uploaded file: {file_path}")
        except ValueError:
            # File is not in uploads directory, don't delete
            pass
        except Exception as e:
            # Log but don't fail if cleanup fails
            logger.warning(f"Failed to clean up uploaded file {url}: {e}")


# Global processor instance
processor = PaperProcessor()
