"""SQLite database operations for queue and paper management."""

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from aira.server.config import server_config


class QueueStatus(str, Enum):
    """Status of a queue item."""

    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class QueueItem(BaseModel):
    """A paper in the processing queue."""

    id: str
    url: str
    initial_notes: str | None = None
    initial_tags: list[str] | None = None
    source: str | None = None  # 'extension', 'shortcut', 'web', 'cli'
    status: QueueStatus = QueueStatus.QUEUED
    error: str | None = None
    title: str | None = None  # Populated after processing
    vault_path: str | None = None  # Path to markdown file
    created_at: datetime
    processed_at: datetime | None = None


def get_db_path() -> Path:
    """Get the database path, creating parent directory if needed."""
    db_path = server_config.database_path
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return db_path


@contextmanager
def get_db_connection():
    """Context manager for database connections."""
    conn = sqlite3.connect(get_db_path(), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db() -> None:
    """Initialize the database schema."""
    with get_db_connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS queue (
                id TEXT PRIMARY KEY,
                url TEXT NOT NULL,
                initial_notes TEXT,
                initial_tags TEXT,
                source TEXT,
                status TEXT NOT NULL DEFAULT 'queued',
                error TEXT,
                title TEXT,
                vault_path TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                processed_at TIMESTAMP
            );

            CREATE INDEX IF NOT EXISTS idx_queue_status ON queue(status);
            CREATE INDEX IF NOT EXISTS idx_queue_created_at ON queue(created_at);
            CREATE UNIQUE INDEX IF NOT EXISTS idx_queue_url ON queue(url);
        """)
        conn.commit()


def _row_to_queue_item(row: sqlite3.Row) -> QueueItem:
    """Convert a database row to a QueueItem."""
    return QueueItem(
        id=row["id"],
        url=row["url"],
        initial_notes=row["initial_notes"],
        initial_tags=json.loads(row["initial_tags"]) if row["initial_tags"] else None,
        source=row["source"],
        status=QueueStatus(row["status"]),
        error=row["error"],
        title=row["title"],
        vault_path=row["vault_path"],
        created_at=datetime.fromisoformat(row["created_at"]),
        processed_at=(
            datetime.fromisoformat(row["processed_at"])
            if row["processed_at"]
            else None
        ),
    )


def add_to_queue(
    url: str,
    initial_notes: str | None = None,
    initial_tags: list[str] | None = None,
    source: str | None = None,
) -> QueueItem:
    """Add a paper to the processing queue.

    Args:
        url: URL of the paper to process
        initial_notes: Optional notes from the user
        initial_tags: Optional tags from the user
        source: Source of the request (extension, shortcut, web, cli)

    Returns:
        The created QueueItem

    Raises:
        ValueError: If the URL already exists in the queue
    """
    item_id = str(uuid.uuid4())
    created_at = datetime.now()

    with get_db_connection() as conn:
        try:
            conn.execute(
                """
                INSERT INTO queue (id, url, initial_notes, initial_tags, source, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item_id,
                    url,
                    initial_notes,
                    json.dumps(initial_tags) if initial_tags else None,
                    source,
                    QueueStatus.QUEUED.value,
                    created_at.isoformat(),
                ),
            )
            conn.commit()
        except sqlite3.IntegrityError:
            raise ValueError(f"URL already exists in queue: {url}")

    return QueueItem(
        id=item_id,
        url=url,
        initial_notes=initial_notes,
        initial_tags=initial_tags,
        source=source,
        status=QueueStatus.QUEUED,
        created_at=created_at,
    )


def get_queue_item(item_id: str) -> QueueItem | None:
    """Get a queue item by ID."""
    with get_db_connection() as conn:
        row = conn.execute(
            "SELECT * FROM queue WHERE id = ?", (item_id,)
        ).fetchone()
        if row:
            return _row_to_queue_item(row)
    return None


def get_queue_item_by_url(url: str) -> QueueItem | None:
    """Get a queue item by URL."""
    with get_db_connection() as conn:
        row = conn.execute(
            "SELECT * FROM queue WHERE url = ?", (url,)
        ).fetchone()
        if row:
            return _row_to_queue_item(row)
    return None


def get_queue(
    status: QueueStatus | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[QueueItem]:
    """Get queue items, optionally filtered by status.

    Args:
        status: Filter by status (optional)
        limit: Maximum number of items to return
        offset: Number of items to skip

    Returns:
        List of QueueItem objects
    """
    with get_db_connection() as conn:
        if status:
            rows = conn.execute(
                """
                SELECT * FROM queue
                WHERE status = ?
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
                """,
                (status.value, limit, offset),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM queue
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            ).fetchall()

        return [_row_to_queue_item(row) for row in rows]


def get_next_queued_item() -> QueueItem | None:
    """Get the next item in the queue to process (oldest first)."""
    with get_db_connection() as conn:
        row = conn.execute(
            """
            SELECT * FROM queue
            WHERE status = ?
            ORDER BY created_at ASC
            LIMIT 1
            """,
            (QueueStatus.QUEUED.value,),
        ).fetchone()
        if row:
            return _row_to_queue_item(row)
    return None


def update_queue_item(
    item_id: str,
    status: QueueStatus | None = None,
    error: str | None = None,
    title: str | None = None,
    vault_path: str | None = None,
) -> QueueItem | None:
    """Update a queue item.

    Args:
        item_id: ID of the item to update
        status: New status (optional)
        error: Error message if failed (optional)
        title: Title of the paper (optional)
        vault_path: Path to the markdown file (optional)

    Returns:
        Updated QueueItem or None if not found
    """
    updates: list[str] = []
    values: list[Any] = []

    if status is not None:
        updates.append("status = ?")
        values.append(status.value)
        if status in (QueueStatus.COMPLETED, QueueStatus.FAILED):
            updates.append("processed_at = ?")
            values.append(datetime.now().isoformat())

    if error is not None:
        updates.append("error = ?")
        values.append(error)

    if title is not None:
        updates.append("title = ?")
        values.append(title)

    if vault_path is not None:
        updates.append("vault_path = ?")
        values.append(vault_path)

    if not updates:
        return get_queue_item(item_id)

    values.append(item_id)

    with get_db_connection() as conn:
        conn.execute(
            f"UPDATE queue SET {', '.join(updates)} WHERE id = ?",
            values,
        )
        conn.commit()

    return get_queue_item(item_id)
