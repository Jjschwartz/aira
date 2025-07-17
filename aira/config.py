from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field


class Config(BaseModel):
    # Model settings
    model_name: str = "claude-opus-4-20250514"
    max_tokens: int = 8000

    # Output settings
    output_directory: Path = Path.home() / "Documents" / "main" / "papers" / "toread"
    output_format: Literal["obsidian", "markdown"] = "obsidian"

    # Processing settings
    timeout: int = Field(default=10, gt=0)
    multi_modal: bool = False


# Global config instance
config = Config()
