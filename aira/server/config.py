"""Server configuration."""

from pathlib import Path

from pydantic_settings import BaseSettings


class ServerConfig(BaseSettings):
    """Server configuration loaded from environment variables."""

    # API settings
    api_key: str = "dev-api-key"  # Override in production
    host: str = "0.0.0.0"
    port: int = 8000

    # Vault settings
    vault_path: Path = Path.home() / "Documents" / "main" / "papers" / "summaries"

    # Database settings
    database_path: Path = Path.home() / ".aira" / "aira.db"

    # Upload settings
    uploads_path: Path = Path.home() / ".aira" / "uploads"

    # model_config = {"env_file": ".env"}


server_config = ServerConfig()
