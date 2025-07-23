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
    valid_tags: list[str] = [
        "ai/capabilities",
        "ai/company",
        "ai/company/alibaba",
        "ai/company/google",
        "ai/company/meta",
        "ai/company/openai",
        "ai/evolutionary-algorithms",
        "ai/future",
        "ai/policy",
        "ai/prediction",
        "ai/safety",
        "ai/safety/alignment",
        "ai/safety/scalable-oversight",
        "ai/search",
        "ai/search/mcts",
        "economics",
        "excalidraw",
        "llm",
        "llm/agent",
        "llm/agent/web",
        "llm/agents",
        "llm/architecture",
        "llm/architecture/transformer",
        "llm/coding",
        "llm/data",
        "llm/evaluation",
        "llm/family",
        "llm/family/gpt",
        "llm/family/llama",
        "llm/family/qwen",
        "llm/fine-tuning",
        "llm/foundation-model",
        "llm/inference-time",
        "llm/moe",
        "llm/opensource",
        "llm/post-training",
        "llm/post-training/preference-learning",
        "llm/pretraining",
        "llm/reasoning",
        "llm/rl",
        "llm/rl/dpo",
        "llm/scaling",
        "llm/search",
        "llm/self-supervised",
        "llm/synthetic-data",
        "read-later",
        "robotics",
        "rl",
        "rl/offline",
        "rl/poligy-gradient",
        "rl/scaling",
    ]

    # Processing settings
    timeout: int = Field(default=10, gt=0)


# Global config instance
config = Config()
