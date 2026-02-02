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
    vault_path: Path = Path.home() / "Documents" / "main" / "papers" / "toread"

    # Database settings
    database_path: Path = Path.home() / ".aira" / "aira.db"

    # Upload settings
    uploads_path: Path = Path.home() / ".aira" / "uploads"

    # LLM settings (inherited from main config, can override)
    model_name: str = "claude-opus-4-5-20251101"
    max_tokens: int = 8000

    # model_config = {"env_file": ".env"}


server_config = ServerConfig()
