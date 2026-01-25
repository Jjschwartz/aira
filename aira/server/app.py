"""FastAPI application for AIRA server."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from aira.server.auth import verify_api_key
from aira.server.database import (
    QueueStatus,
    add_to_queue,
    get_queue,
    get_queue_item,
    get_queue_item_by_url,
    init_db,
)
from aira.server.models import (
    HealthResponse,
    IngestRequest,
    IngestResponse,
    QueueItemResponse,
    QueueResponse,
)
from aira.server.processor import processor

# Load .env file
env_path = Path.cwd() / ".env"
if env_path.exists():
    load_dotenv(env_path)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    logger.info("Initializing database...")
    init_db()

    logger.info("Starting background processor...")
    await processor.start()

    yield

    # Shutdown
    logger.info("Stopping background processor...")
    await processor.stop()


app = FastAPI(
    title="AIRA Server",
    description="API for paper ingestion and management",
    version="0.1.0",
    lifespan=lifespan,
)

# Add CORS middleware for browser extension
app.add_middleware(
    CORSMiddleware,  # ty:ignore[invalid-argument-type]
    allow_origins=["*"],  # Allow all origins for extension
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Health check endpoint (no auth required)."""
    return HealthResponse()


@app.post("/ingest", response_model=IngestResponse)
async def ingest_paper(
    request: IngestRequest,
    _: str = Depends(verify_api_key),
) -> IngestResponse:
    """Queue a paper for ingestion.

    Args:
        request: The ingestion request containing the URL and optional metadata

    Returns:
        Response with the queue item ID and status
    """
    # Check if URL already exists
    existing = get_queue_item_by_url(request.url)
    if existing:
        if existing.status == QueueStatus.FAILED:
            # Allow re-processing of failed items by updating status
            from aira.server.database import update_queue_item

            update_queue_item(existing.id, status=QueueStatus.QUEUED, error=None)
            return IngestResponse(
                id=existing.id,
                status=QueueStatus.QUEUED,
                message="Paper re-queued for processing (previous attempt failed)",
            )
        else:
            raise HTTPException(
                status_code=409,
                detail=f"Paper already exists in queue with status: {existing.status.value}",
            )

    try:
        item = add_to_queue(
            url=request.url,
            initial_notes=request.notes,
            initial_tags=request.tags,
            source=request.source,
        )
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))

    return IngestResponse(
        id=item.id,
        status=item.status,
        message="Paper queued for processing",
    )


@app.get("/queue", response_model=QueueResponse)
async def get_processing_queue(
    status: QueueStatus | None = Query(None, description="Filter by status"),
    limit: int = Query(50, ge=1, le=100, description="Maximum items to return"),
    offset: int = Query(0, ge=0, description="Number of items to skip"),
    _: str = Depends(verify_api_key),
) -> QueueResponse:
    """Get the processing queue.

    Args:
        status: Optional filter by status
        limit: Maximum number of items to return
        offset: Number of items to skip for pagination

    Returns:
        List of queue items
    """
    items = get_queue(status=status, limit=limit, offset=offset)

    return QueueResponse(
        items=[
            QueueItemResponse(
                id=item.id,
                url=item.url,
                status=item.status,
                title=item.title,
                error=item.error,
                source=item.source,
                created_at=item.created_at,
                processed_at=item.processed_at,
            )
            for item in items
        ],
        total=len(items),
    )


@app.get("/queue/{item_id}", response_model=QueueItemResponse)
async def get_queue_item_by_id(
    item_id: str,
    _: str = Depends(verify_api_key),
) -> QueueItemResponse:
    """Get a specific queue item by ID.

    Args:
        item_id: The ID of the queue item

    Returns:
        The queue item details
    """
    item = get_queue_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Queue item not found")

    return QueueItemResponse(
        id=item.id,
        url=item.url,
        status=item.status,
        title=item.title,
        error=item.error,
        source=item.source,
        created_at=item.created_at,
        processed_at=item.processed_at,
    )
