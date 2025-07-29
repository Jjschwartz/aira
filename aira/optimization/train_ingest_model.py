"""Main optimization script for DSPy prompt tuning."""

import argparse
from pathlib import Path
from typing import List

import dspy

from aira.optimization.config import configure_dspy
from aira.optimization.dataset import (
    DataExample,
    load_dataset,
    print_dataset_stats,
    split_dataset,
)
from aira.optimization.ingest_model import (
    IngestModel,
    create_ingest_metric,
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
    """Optimize the ingest model using the reward model.

    Args:
        train_examples: Training examples
        val_examples: Validation examples
        reward_model: Optimized reward model for evaluation
        output_dir: Directory to save optimized model

    Returns:
        Optimized ingest pipeline
    """
    print("=" * 50)
    print("STAGE 2: Optimizing Ingest Model")
    print("=" * 50)

    # Create ingest pipeline
    ingest_pipeline = IngestModel()

    # Convert examples to DSPy format for ingest model training
    # For ingest model, we only need the source (x) as input
    # and will evaluate using the reward model
    dspy_train_examples = []
    for example in train_examples:
        dspy_example = dspy.Example(
            source=example.source,
        ).with_inputs("source")
        dspy_train_examples.append(dspy_example)

    # Convert validation examples
    dspy_val_examples = []
    for example in val_examples:
        # Here we need to include the quality score to use in our validation of the ingest model
        dspy_example = dspy.Example(
            source=example.source,
            quality_score=example.quality_score,
        ).with_inputs("source")
        dspy_val_examples.append(dspy_example)

    print(f"Training ingest model with {len(dspy_train_examples)} examples")
    print(f"Validation set size: {len(dspy_val_examples)}")

    # Create metric using reward model
    ingest_metric = create_ingest_metric(reward_model)

    # Use MIPROv2 optimizer for ingest model (more sophisticated)
    optimizer = dspy.MIPROv2(
        metric=ingest_metric,
        # num_candidates=OPTIMIZATION_CONFIG["num_candidate_programs"],
        # init_temperature=1.0,
    )

    # Compile the ingest model
    print("Compiling ingest model...")
    compiled_ingest_model = optimizer.compile(
        ingest_pipeline,
        trainset=dspy_train_examples,
    )

    # Evaluate on validation set
    print("Evaluating ingest model on validation set...")
    val_scores = []

    for i, example in enumerate(dspy_val_examples):
        try:
            print(f"Evaluating example {i + 1}/{len(dspy_val_examples)}")
            source, formatted_title, generated_markdown = compiled_ingest_model(
                source=example.source
            )
            reward_pred = reward_model(
                source=source, title=formatted_title, content=generated_markdown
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

    ingest_model_path = output_dir / "ingest_model.json"
    compiled_ingest_model.save(ingest_model_path)
    print(f"Saved optimized ingest model to: {ingest_model_path}")
    return compiled_ingest_model


def main():
    """Main optimization script."""
    parser = argparse.ArgumentParser(description="Optimize AIRA prompts using DSPy")
    parser.add_argument("dataset", help="Path to JSONL dataset file")
    parser.add_argument("reward_model", help="Path to reward model file")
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
    examples = load_dataset(args.dataset)
    print_dataset_stats(examples)

    train_examples, val_examples = split_dataset(examples, args.train_ratio)
    print(
        f"\nSplit into {len(train_examples)} training and {len(val_examples)} validation examples"
    )

    reward_model = RewardModel().load(args.reward_model)

    optimize_ingest_model(train_examples, val_examples, reward_model, output_dir)

    print("\nOptimization complete!")
    print(f"Models saved to: {output_dir}")


if __name__ == "__main__":
    main()
