from pathlib import Path
from pydantic import BaseModel, Field


class Config(BaseModel):
    # Model settings
    model_name: str = "claude-3-5-sonnet-20240620"
    max_tokens: int = Field(default=2048, gt=0)
    
    # Output settings
    output_directory: Path = Path.home() / "Documents" / "Obsidian" / "TO READ"
    output_format: str = Field(default="obsidian", pattern="^(obsidian|markdown)$")
    
    # Processing settings
    timeout: int = Field(default=10, gt=0)
    multi_modal: bool = False


# Global config instance
config = Config()