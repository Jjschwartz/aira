from functools import cached_property
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, computed_field

# Model name patterns for auto-detection
MODEL_PATTERNS: dict[str, list[str]] = {
    "claude": ["claude-"],
    "openai": ["gpt-", "o1-", "o3-"],
    "gemini": ["gemini-"],
}


class Config(BaseModel):
    # Model settings
    model_name: str = "claude-opus-4-5-20251101"
    max_tokens: int = 8000

    @computed_field
    @cached_property
    def provider(self) -> str:
        """Auto-detect the provider from the model name."""
        model_lower = self.model_name.lower()
        for provider_name, patterns in MODEL_PATTERNS.items():
            if any(pattern in model_lower for pattern in patterns):
                return provider_name
        raise ValueError(
            f"Unknown provider for model: {self.model_name}. "
            f"Supported patterns: {MODEL_PATTERNS}"
        )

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
        "ai",
        "ai/capabilities",
        "ai/company",
        "ai/company/alibaba",
        "ai/company/anthropic",
        "ai/company/arc",
        "ai/company/bytedance",
        "ai/company/deepseek",
        "ai/company/epochai",
        "ai/company/far-ai",
        "ai/company/google",
        "ai/company/google/deepmind",
        "ai/company/meta",
        "ai/company/mistralai",
        "ai/company/minimax",
        "ai/company/moonshotai",
        "ai/company/openai",
        "ai/foundation-model",
        "ai/future",
        "ai/map-elites",
        "ai/memory",
        "ai/policy",
        "ai/prediction",
        "ai/safety",
        "ai/safety/alignment",
        "ai/safety/eliciting-latent-knowledge",
        "ai/safety/inverse-scaling",
        "ai/safety/jail-break",
        "ai/safety/mechanistic-interpretability",
        "ai/safety/model-organism",
        "ai/safety/prediction",
        "ai/safety/reward-model",
        "ai/safety/scalable-oversight",
        "ai/safety/scenario",
        "ai/safety/x-risk",
        "ai/scaling",
        "ai/search",
        "ai/search/mcts",
        "dl",
        "dl/generalization",
        "dl/grokking",
        "economics",
        "evolutionary-algorithms",
        "excalidraw",
        "imitation-learning",
        "llm",
        "llm/agents",
        "llm/agents/tool-use",
        "llm/agents/web",
        "llm/architecture",
        "llm/architecture/transformer",
        "llm/coding",
        "llm/coding/swe",
        "llm/data",
        "llm/distillation",
        "llm/evaluation",
        "llm/evaluation/maths",
        "llm/family",
        "llm/family/deepseek",
        "llm/family/gpt",
        "llm/family/llama",
        "llm/family/qwen",
        "llm/fine-tuning",
        "llm/foundation-model",
        "llm/inference-time",
        "llm/moe",
        "llm/opensource",
        "llm/post-training",
        "llm/post-training/instruction-following",
        "llm/post-training/preference-learning",
        "llm/pretraining",
        "llm/prompt-tuning",
        "llm/reasoning",
        "llm/rl",
        "llm/rl/dpo",
        "llm/rlhf",
        "llm/scaling",
        "llm/search",
        "llm/self-supervised",
        "llm/synthetic-data",
        "llm/vision",
        "llm/vla",
        "llm/vlm",
        "multiagent",
        "multiagent/adhoc-teamwork",
        "multiagent/competitive",
        "multiagent/coordination",
        "multiagent/diversity",
        "multiagent/game-theory",
        "multiagent/hci",
        "multiagent/population-based",
        "multiagent/recursive-reasoning",
        "multiagent/rl",
        "multiagent/rl/ppo",
        "multiagent/rl/psro",
        "multiagent/social-dilemma",
        "multiagent/zero-shot-coordination",
        "multiagent/zero-sum",
        "mutual-information",
        "philosophy-of-mind",
        "quality-diversity",
        "read-later",
        "review",
        "rl",
        "rl/hierachical",
        "rl/intrinsic-reward",
        "rl/inverse-rl",
        "rl/meta-learning",
        "rl/offline",
        "rl/policy-gradient",
        "rl/recurrent",
        "rl/scaling",
        "rl/skill-discovery",
        "rl/theory",
        "robotics",
        "robotics/hri",
        "robotics/humanoid",
        "robotics/safety",
    ]

    # Processing settings
    timeout: int = Field(default=10, gt=0)


# Global config instance
config = Config()
