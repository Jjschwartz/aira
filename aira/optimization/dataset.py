import argparse
import random
from pathlib import Path
from typing import List

from pydantic import BaseModel, Field

from aira.parse_source import parse_source

BIN_VALUES = [0.0, 0.25, 0.5, 0.75, 1.0]


class DataExample(BaseModel):
    """Single example from the optimization dataset."""

    source: str = Field(..., description="URL to paper or article")
    source_content: str = Field(..., description="Content of the original source")
    title: str = Field(..., description="Title of the paper or article")
    tags: list[str] = Field(..., description="List of tags for the paper or article")
    content: str = Field(..., description="Markdown formatted summary of the document")
    quality_score: float = Field(
        ..., ge=0.0, le=1.0, description="Quality score in range [0, 1]"
    )


def load_dataset(dataset_path: str | Path) -> List[DataExample]:
    """Load dataset from JSONL file."""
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


def _sort_examples_into_bins_by_reward(
    examples: List[DataExample],
) -> List[List[DataExample]]:
    """Sort examples into bins based on the reward."""
    # Show reward distribution in bins
    bins = [[] for _ in BIN_VALUES]
    for example in examples:
        reward = example.quality_score
        for i in range(len(BIN_VALUES)):
            if (i == len(BIN_VALUES) - 1 and reward == BIN_VALUES[i]) or BIN_VALUES[
                i
            ] <= reward < BIN_VALUES[i + 1]:
                bins[i].append(example)
                break
    return bins


def split_dataset(
    examples: List[DataExample], train_ratio: float = 0.8, seed: int = 42
) -> tuple[List[DataExample], List[DataExample]]:
    """Split dataset into train and validation sets."""
    if not (0.0 < train_ratio < 1.0):
        raise ValueError(f"train_ratio must be between 0 and 1, got {train_ratio}")

    # Shuffle examples
    rng = random.Random(seed)
    rng.shuffle(examples)

    # Ensure we get a good distribution of rewards in the train and val sets
    # by first dividing the examples into bins based on the reward
    # and then sampling according to the ratio from each bin
    bins = _sort_examples_into_bins_by_reward(examples)

    train_examples = []
    val_examples = []
    for i in range(len(BIN_VALUES)):
        bin_examples = bins[i]
        bin_size = len(bin_examples)
        train_size = int(bin_size * train_ratio)
        train_examples.extend(bin_examples[:train_size])
        val_examples.extend(bin_examples[train_size:])

    return train_examples, val_examples


def filter_dataset_for_non_downloadable_sources(
    examples: List[DataExample],
) -> List[DataExample]:
    """Filter out examples with non-downloadable sources."""
    filtered_examples = []
    for example in examples:
        try:
            parse_source(example.source)
            filtered_examples.append(example)
        except Exception as e:
            print(f"Skipping example {example.source} due to error: {e}")
            continue
    return filtered_examples


def replace_source_with_downloaded_source(
    examples: List[DataExample],
    *,
    model_name: str | None = None,
    token_limit: int | None = None,
    filter_non_downloadable: bool = True,
) -> List[DataExample]:
    """Replace the source with the downloaded source."""
    processed_examples = []
    for example in examples:
        try:
            parsed_source = parse_source(
                example.source,
                model_name=model_name,
                token_limit=token_limit,
            )
            processed_examples.append(
                DataExample(
                    source=parsed_source,
                    title=example.title,
                    tags=example.tags,
                    content=example.content,
                    quality_score=example.quality_score,
                )
            )
        except Exception as e:
            if filter_non_downloadable:
                print(f"Skipping example {example.source} due to error: {e}")
                continue
            else:
                raise e
    return processed_examples


def print_dataset_stats(examples: List[DataExample]) -> None:
    """Print basic statistics about the dataset."""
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
    bins = _sort_examples_into_bins_by_reward(examples)

    print("  Reward distribution:")
    for i, bin_examples in enumerate(bins):
        count = len(bin_examples)
        bin_range = (
            f"[{BIN_VALUES[i]:.2f}-{BIN_VALUES[i]:.2f}]"
            if i == len(bins) - 1
            else f"[{BIN_VALUES[i]:.2f}-{BIN_VALUES[i + 1]:.2f}]"
        )
        print(f"    {bin_range}: {count} examples")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset_path", type=str)
    args = parser.parse_args()

    examples = load_dataset(args.dataset_path)
    print_dataset_stats(examples)

    # Print stats for train and val sets
    train_examples, val_examples = split_dataset(examples, train_ratio=0.8, seed=42)
    print("Train set:")
    print("-" * 10)
    print_dataset_stats(train_examples)
    print("-" * 10)
    print("Val set:")
    print("-" * 10)
    print_dataset_stats(val_examples)
