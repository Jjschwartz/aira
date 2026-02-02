"""API request and response models."""

from datetime import datetime

from pydantic import BaseModel, Field

from aira.server.database import QueueStatus


class IngestRequest(BaseModel):
    """Request to ingest a paper."""

    url: str = Field(..., description="URL of the paper to ingest")
    notes: str | None = Field(None, description="Optional notes about the paper")
    tags: list[str] | None = Field(None, description="Optional tags for the paper")
    source: str | None = Field(
        None, description="Source of the request (extension, shortcut, web, cli)"
    )


class IngestFileRequest(BaseModel):
    """Request to ingest a paper from uploaded file content."""

    filename: str = Field(..., description="Original filename of the uploaded file")
    content: str = Field(..., description="Base64-encoded file content")
    notes: str | None = Field(None, description="Optional notes about the paper")
    tags: list[str] | None = Field(None, description="Optional tags for the paper")
    source: str | None = Field(
        None, description="Source of the request (extension, shortcut, web, cli)"
    )


class IngestResponse(BaseModel):
    """Response after queuing a paper for ingestion."""

    id: str = Field(..., description="Unique ID of the queued item")
    status: QueueStatus = Field(..., description="Status of the item")
    message: str = Field(..., description="Human-readable message")


class QueueItemResponse(BaseModel):
    """A single item in the queue."""

    id: str
    url: str
    status: QueueStatus
    title: str | None = None
    error: str | None = None
    source: str | None = None
    created_at: datetime
    processed_at: datetime | None = None


class QueueResponse(BaseModel):
    """Response containing queue items."""

    items: list[QueueItemResponse]
    total: int


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "ok"
    version: str = "0.1.0"
