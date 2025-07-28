"""Configuration for DSPy optimization."""

import os
from typing import Literal

import dspy


def configure_dspy(
    model: Literal[
        "claude-sonnet-4-20250514", "claude-opus-4-20250514"
    ] = "claude-sonnet-4-20250514",
    api_key: str | None = None,
    max_tokens: int = 4000,
) -> None:
    """Configure DSPy with Claude models.

    Args:
        model: Claude model to use
        api_key: Anthropic API key (if None, will try ANTHROPIC_API_KEY env var)
        max_tokens: Maximum tokens for generation

    Raises:
        ValueError: If API key is not provided and not found in environment
    """
    if api_key is None:
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if api_key is None:
            raise ValueError(
                "Anthropic API key must be provided either as parameter or "
                "via ANTHROPIC_API_KEY environment variable"
            )

    # Configure DSPy with Anthropic Claude
    lm = dspy.LM(
        model=f"anthropic/{model}",
        api_key=api_key,
        max_tokens=max_tokens,
    )

    dspy.configure(lm=lm)

    print(f"Configured DSPy with model: {model}")


# Default optimization settings
OPTIMIZATION_CONFIG = {
    "max_bootstrapped_demos": 8,
    "max_labeled_demos": 16,
    "num_candidate_programs": 16,
    "num_threads": 4,
}
