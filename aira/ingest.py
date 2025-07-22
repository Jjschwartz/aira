"""Core ingestion functions for processing various source types."""

from aira.source_handlers import parse_source
from aira.types import ContentT


def ingest_source(source: str) -> ContentT:
    """Ingest content from a source (URL or file path).
    
    This is the main entry point for ingesting content from various sources.
    It normalizes different source types into a common format for processing.
    
    Args:
        source: The source to ingest (URL or file path)
        
    Returns:
        Normalized content in LLM message block format
        
    Raises:
        ValueError: If source type cannot be determined or handled
        RuntimeError: If processing fails
    """
    return parse_source(source)


def extract_metadata(source_content: ContentT) -> dict:
    """Extract metadata from ingested content.
    
    This function will extract basic metadata from the content such as
    content type, source information, etc.
    
    Args:
        source_content: The normalized content from ingest_source
        
    Returns:
        Dictionary containing extracted metadata
    """
    metadata = {
        "content_type": source_content.get("type", "unknown"),
    }
    
    # Add source-specific metadata
    if source_content.get("type") == "document":
        source_info = source_content.get("source", {})
        metadata["source_type"] = source_info.get("type", "unknown")
        if source_info.get("type") == "url":
            metadata["source_url"] = source_info.get("url")
    
    return metadata