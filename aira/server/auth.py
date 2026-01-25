"""API key authentication."""

from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

from aira.server.config import server_config

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(api_key: str | None = Security(api_key_header)) -> str:
    """Verify the API key from the request header.

    Args:
        api_key: The API key from the X-API-Key header

    Returns:
        The validated API key

    Raises:
        HTTPException: If the API key is missing or invalid
    """
    if api_key is None:
        raise HTTPException(
            status_code=401,
            detail="Missing API key. Include X-API-Key header.",
        )
    if api_key != server_config.api_key:
        raise HTTPException(
            status_code=403,
            detail="Invalid API key.",
        )
    return api_key
