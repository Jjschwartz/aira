"""Main optimization script for DSPy prompt tuning."""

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
)
from aira.optimization.ingest_model import (
    IngestModel,
    create_ingest_metric,
    parse_article_from_prediction,
)
from aira.optimization.reward_model import (
    RewardModel,
    parse_quality_score,
)


def optimize_ingest_model(
    train_examples: List[DataExample],
    val_examples: List[DataExample],
    reward_model: RewardModel,
    output_dir: Path,
) -> IngestModel:
    """Optimize the ingest model using the reward model."""
    print("=" * 50)
    print("STAGE 2: Optimizing Ingest Model")
    print("=" * 50)

    ingest_model = IngestModel()

    # Convert examples to DSPy format for ingest model training
    # For ingest model, we only need the source (x) as input
    # and will evaluate using the reward model
    dspy_train_examples = []
    for example in train_examples:
        dspy_example = dspy.Example(
            source=example.source,
            source_content=example.source_content,
        ).with_inputs("source", "source_content")
        dspy_train_examples.append(dspy_example)

    dspy_val_examples = []
    for example in val_examples:
        # Here we need to include the quality score to use in our validation of the ingest model
        dspy_example = dspy.Example(
            source=example.source,
            source_content=example.source_content,
            quality_score=example.quality_score,
        ).with_inputs("source", "source_content")
        dspy_val_examples.append(dspy_example)

    print(f"Training ingest model with {len(dspy_train_examples)} examples")
    print(f"Validation set size: {len(dspy_val_examples)}")

    # Create metric using reward model
    ingest_metric = create_ingest_metric(reward_model)

    # Use MIPROv2 optimizer for ingest model (more sophisticated)
    optimizer = dspy.MIPROv2(
        metric=ingest_metric,
        auto="light",
        max_bootstrapped_demos=0,
        max_labeled_demos=0,
    )

    print("Compiling ingest model...")
    compiled_ingest_model = optimizer.compile(
        ingest_model,
        trainset=dspy_train_examples,
    )

    print(f"Compiled ingest model: {compiled_ingest_model}")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    ingest_model_path = output_dir / f"ingest_model_{timestamp}.json"
    compiled_ingest_model.save(ingest_model_path)
    print(f"Saved optimized ingest model to: {ingest_model_path}")

    # Evaluate on validation set
    print("Evaluating ingest model on validation set...")
    val_scores = []

    for i, example in enumerate(dspy_val_examples):
        try:
            print(f"Evaluating example {i + 1}/{len(dspy_val_examples)}")
            pred = compiled_ingest_model(
                source=example.source,
                source_content=example.source_content,
            )
            article = parse_article_from_prediction(pred, example.source)
            reward_pred = reward_model(
                source=example.source,
                source_content=example.source_content,
                title=article.title,
                tags=article.tags,
                content=article.summary,
            )
            quality_score = parse_quality_score(reward_pred)
            original_score = example.quality_score
            val_scores.append(quality_score)
            print(
                f"Generated quality: {quality_score:.3f}, Original: {original_score:.3f}"
            )

        except Exception as e:
            print(f"Error evaluating example {i + 1}: {e}")
            val_scores.append(0.0)

    avg_val_score = sum(val_scores) / len(val_scores) if val_scores else 0.0
    print(f"\nIngest Model Average Quality Score: {avg_val_score:.3f}")

    return compiled_ingest_model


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
        "--reward-model",
        help="Path to reward model file",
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

    print(f"Loading reward model from {args.reward_model}")
    reward_model = RewardModel()
    reward_model.load(args.reward_model)
    print(f"Loaded reward model: {reward_model}")

    print("Testing reward model...")
    pred = reward_model(
        source="https://arxiv.org/abs/2109.08664",
        source_content="testing",
        title="testing",
        tags=["testing"],
        content="testing",
    )
    print(f"Pred: {pred}")
    print(f"Quality score: {parse_quality_score(pred)}")
    print("Reward model test complete")

    optimize_ingest_model(train_examples, val_examples, reward_model, output_dir)

    print("\nOptimization complete!")
    print(f"Models saved to: {output_dir}")


if __name__ == "__main__":
    main()
