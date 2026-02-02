"""FastAPI application for AIRA server."""

import base64
import logging
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from aira.server.auth import verify_api_key
from aira.server.config import server_config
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
    IngestFileRequest,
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


@app.post("/ingest/file", response_model=IngestResponse)
async def ingest_file(
    request: IngestFileRequest,
    _: str = Depends(verify_api_key),
) -> IngestResponse:
    """Queue an uploaded file for ingestion.

    This endpoint accepts base64-encoded file content, saves it to the uploads
    directory, and queues it for processing. Used by the browser extension for
    local file:// URLs.

    Args:
        request: The file ingestion request containing filename, content, and metadata

    Returns:
        Response with the queue item ID and status
    """
    # Validate filename
    if not request.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported for file uploads",
        )

    # Decode base64 content
    try:
        file_content = base64.b64decode(request.content)
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid base64 content: {e}",
        )

    # Create uploads directory if it doesn't exist
    server_config.uploads_path.mkdir(parents=True, exist_ok=True)

    # Generate unique filename: {uuid}_{original_filename}
    unique_id = str(uuid.uuid4())[:8]
    safe_filename = Path(request.filename).name  # Strip any path components
    upload_filename = f"{unique_id}_{safe_filename}"
    upload_path = server_config.uploads_path / upload_filename

    # Save file
    try:
        upload_path.write_bytes(file_content)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to save uploaded file: {e}",
        )

    # Use the local file path as the "url" for the queue
    file_path_str = str(upload_path)

    # Check if this file path already exists in queue
    existing = get_queue_item_by_url(file_path_str)
    if existing:
        # Clean up the uploaded file since we won't use it
        upload_path.unlink(missing_ok=True)

        if existing.status == QueueStatus.FAILED:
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
                detail=f"File already exists in queue with status: {existing.status.value}",
            )

    try:
        item = add_to_queue(
            url=file_path_str,
            initial_notes=request.notes,
            initial_tags=request.tags,
            source=request.source,
        )
    except ValueError as e:
        # Clean up uploaded file on error
        upload_path.unlink(missing_ok=True)
        raise HTTPException(status_code=409, detail=str(e))

    logger.info(f"Uploaded file saved to {upload_path}, queued as {item.id}")

    return IngestResponse(
        id=item.id,
        status=item.status,
        message="File uploaded and queued for processing",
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
