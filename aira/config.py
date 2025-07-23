from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field


class Config(BaseModel):
    # Model settings
    model_name: str = "claude-opus-4-20250514"
    max_tokens: int = 8000

    # Output settings
    output_format: Literal["obsidian", "markdown"] = "obsidian"
    output_directory: Path = Path.home() / "Documents" / "main" / "papers" / "toread"

    # Template settings
    template_file: Path = (
        Path.home() / "Documents" / "templates" / "paper_summary_template.md"
    )

    # tag settings
    read_later_tag: str = "read-later"
    skimmed_tag: str = "skimmed"
    read_tag: str = "read"

    # Processing settings
    timeout: int = Field(default=10, gt=0)


# Global config instance
config = Config()
