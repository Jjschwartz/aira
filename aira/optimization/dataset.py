"""Dataset loading utilities for DSPy optimization."""

from pathlib import Path
from typing import List

from pydantic import BaseModel, Field


class DataExample(BaseModel):
    """Single example from the optimization dataset."""

    source: str = Field(..., description="URL to paper or article")
    title: str = Field(..., description="Title of the paper or article")
    tags: list[str] = Field(..., description="List of tags for the paper or article")
    content: str = Field(..., description="Markdown formatted summary of the document")
    quality_score: float = Field(
        ..., ge=0.0, le=1.0, description="Quality score in range [0, 1]"
    )


def load_dataset(dataset_path: str | Path) -> List[DataExample]:
    """Load dataset from JSONL file.

    Args:
        dataset_path: Path to JSONL file containing dataset

    Returns:
        List of DataExample objects

    Raises:
        FileNotFoundError: If dataset file doesn't exist
        ValueError: If dataset format is invalid
    """
    dataset_path = Path(dataset_path)

    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset file not found: {dataset_path}")

    examples = []
    for line in dataset_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        examples.append(DataExample.model_validate_json(line))

    if not examples:
        raise ValueError(f"No valid examples found in dataset: {dataset_path}")

    return examples


def split_dataset(
    examples: List[DataExample], train_ratio: float = 0.8
) -> tuple[List[DataExample], List[DataExample]]:
    """Split dataset into train and validation sets.

    Args:
        examples: List of data examples
        train_ratio: Ratio of examples to use for training

    Returns:
        Tuple of (train_examples, val_examples)
    """
    if not (0.0 < train_ratio < 1.0):
        raise ValueError(f"train_ratio must be between 0 and 1, got {train_ratio}")

    split_idx = int(len(examples) * train_ratio)

    return examples[:split_idx], examples[split_idx:]


def print_dataset_stats(examples: List[DataExample]) -> None:
    """Print basic statistics about the dataset.

    Args:
        examples: List of data examples
    """
    if not examples:
        print("Empty dataset")
        return

    rewards = [ex.quality_score for ex in examples]

    print("Dataset Statistics:")
    print(f"  Total examples: {len(examples)}")
    print(f"  Reward range: [{min(rewards):.3f}, {max(rewards):.3f}]")
    print(f"  Mean reward: {sum(rewards) / len(rewards):.3f}")
    print(f"  Unique sources: {len(set(ex.source for ex in examples))}")

    # Show reward distribution in bins
    bins = [0.0, 0.25, 0.5, 0.75, 1.0]
    counts = [0] * (len(bins) - 1)

    for reward in rewards:
        for i in range(len(bins) - 1):
            if bins[i] <= reward <= bins[i + 1]:
                counts[i] += 1
                break

    print("  Reward distribution:")
    for i in range(len(counts)):
        print(f"    [{bins[i]:.1f}-{bins[i + 1]:.1f}]: {counts[i]} examples")
