import argparse
from datetime import datetime
from pathlib import Path
from typing import List

import dspy

from aira.optimization.config import configure_dspy
from aira.optimization.dataset import (
    DataExample,
    load_dataset,
    print_dataset_stats,
    replace_source_with_downloaded_source,
    split_dataset,
)
from aira.optimization.reward_model import (
    RewardModel,
    parse_quality_score,
    reward_metric,
)


def optimize_reward_model(
    train_examples: List[DataExample], val_examples: List[DataExample], output_dir: Path
) -> RewardModel:
    """Optimize the reward model using DSPy."""
    print("=" * 50)
    print("STAGE 1: Optimizing Reward Model")
    print("=" * 50)

    # Create reward model
    reward_model = RewardModel()

    # Convert examples to DSPy format for reward model training
    dspy_train_examples = []
    for example in train_examples:
        # Create input/output pair for reward model
        dspy_example = dspy.Example(
            source=example.source,
            source_content=example.source_content,
            title=example.title,
            tags=example.tags,
            content=example.content,
            quality_score=example.quality_score,
        ).with_inputs("source", "source_content", "title", "tags", "content")

        dspy_train_examples.append(dspy_example)

    # Convert validation examples
    dspy_val_examples = []
    for example in val_examples:
        dspy_example = dspy.Example(
            source=example.source,
            source_content=example.source_content,
            title=example.title,
            tags=example.tags,
            content=example.content,
            quality_score=example.quality_score,
        ).with_inputs("source", "source_content", "title", "tags", "content")

        dspy_val_examples.append(dspy_example)

    print(f"Training reward model with {len(dspy_train_examples)} examples")
    print(f"Validation set size: {len(dspy_val_examples)}")

    # Use BootstrapFewShot optimizer for reward model
    optimizer = dspy.MIPROv2(
        metric=reward_metric,
        auto="light",  # can be ["light", "medium", "heavy"],
        max_bootstrapped_demos=0,
        max_labeled_demos=0,
        # prompt_model=<model_name>,
        # task_model=<model_name>,
        # teacher_settings=<dict | None>,
        # max_bootstrapped_demos=4,
        # max_labeled_demos=4,
        # num_candidates=<int | None>,
        # max_errors=<int | None>,
        # seed=9,
        # init_temperature=0.5,
    )

    # Compile the reward model
    print("Compiling reward model...")
    compiled_reward_model = optimizer.compile(
        reward_model, trainset=dspy_train_examples
    )

    print(f"Compiled reward model: {compiled_reward_model}")
    # Save the optimized reward model
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    reward_model_path = output_dir / f"reward_model_{timestamp}.json"
    compiled_reward_model.save(reward_model_path)
    print(f"Saved optimized reward model to: {reward_model_path}")

    # Evaluate on validation set
    print("Evaluating reward model on validation set...")
    val_scores = []

    for example in dspy_val_examples:
        try:
            pred = compiled_reward_model(
                source=example.source,
                source_content=example.source_content,
                title=example.title,
                tags=example.tags,
                content=example.content,
            )

            predicted_score = parse_quality_score(pred)
            expected_score = example.quality_score

            accuracy = 1.0 - abs(predicted_score - expected_score)
            val_scores.append(accuracy)

            print(
                f"Expected: {expected_score:.3f}, Predicted: {predicted_score:.3f}, Accuracy: {accuracy:.3f}"
            )

        except Exception as e:
            print(f"Error evaluating example: {e}")
            val_scores.append(0.0)

    avg_val_score = sum(val_scores) / len(val_scores) if val_scores else 0.0
    print(f"\nReward Model Validation Accuracy: {avg_val_score:.3f}")

    return compiled_reward_model


def main():
    """Main optimization script."""
    parser = argparse.ArgumentParser(description="Optimize AIRA prompts using DSPy")
    parser.add_argument(
        "--train-dataset",
        help="Path to JSONL train dataset file",
        required=True,
    )
    parser.add_argument(
        "--val-dataset",
        help="Path to JSONL val dataset file",
        required=True,
    )
    parser.add_argument(
        "--output-dir",
        default="./optimized_models",
        help="Output directory for optimized models",
    )
    parser.add_argument(
        "--model",
        choices=["claude-sonnet-4-20250514", "claude-opus-4-20250514"],
        default="claude-sonnet-4-20250514",
        help="Claude model to use",
    )
    parser.add_argument(
        "--train-ratio",
        type=float,
        default=0.8,
        help="Ratio of data to use for training",
    )
    args = parser.parse_args()

    # Create output directory
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Configure DSPy
    print("Configuring DSPy...")
    configure_dspy(model=args.model)

    # Load and split dataset
    print("Loading dataset...")
    train_examples = load_dataset(args.train_dataset)
    print("Train set:")
    print("-" * 10)
    print_dataset_stats(train_examples)
    print("-" * 10)
    val_examples = load_dataset(args.val_dataset)
    print("Val set:")
    print("-" * 10)
    print_dataset_stats(val_examples)
    print("-" * 10)

    optimize_reward_model(train_examples, val_examples, output_dir)

    print("\nOptimization complete!")
    print(f"Models saved to: {output_dir}")


if __name__ == "__main__":
    main()
