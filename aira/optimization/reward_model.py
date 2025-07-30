import re
import traceback
from warnings import warn

import dspy

from aira.optimization.dataset import DataExample


class RewardModelSignature(dspy.Signature):
    """Signature for evaluating the quality of AIRA ingest output."""

    source: str = dspy.InputField(desc="URL to paper or article")
    source_content: str = dspy.InputField(desc="Content of the original source")
    title: str = dspy.InputField(desc="Title of the paper or article")
    tags: list[str] = dspy.InputField(desc="List of tags for the paper or article")
    content: str = dspy.InputField(desc="Markdown formatted summary of the document")
    quality_score: float = dspy.OutputField(
        desc="Quality score of the tags and content between 0.0 and 1.0, where 1.0 is the best quality"
    )


class RewardModel(dspy.Module):
    """DSPy module for evaluating ingest output quality.

    This model takes a source URL, title, tags, and generated markdown output,
    and returns a quality score between 0 and 1.
    """

    def __init__(self):
        super().__init__()
        self.evaluate = dspy.ChainOfThought(RewardModelSignature)

    def forward(
        self,
        source: str,
        source_content: str,
        title: str,
        tags: list[str],
        content: str,
    ) -> dspy.Prediction:
        """Evaluate the quality of generated markdown."""
        return self.evaluate(
            source=source,
            source_content=source_content,
            title=title,
            tags=tags,
            content=content,
        )


def parse_quality_score(prediction: dspy.Prediction) -> float:
    """Parse quality score from DSPy prediction."""
    score = prediction.quality_score
    if isinstance(score, (int, float)):
        score = float(score)
    elif isinstance(score, str):
        score_text = score.strip()
        # Try to extract number from text
        numbers = re.findall(r"\d*\.?\d+", score_text)
        score = float(numbers[0])
    else:
        raise ValueError(f"Invalid score type: {type(score)}")

    if not (0.0 <= score <= 1.0):
        raise ValueError(f"Score out of range [0, 1]: {score}")
    return score


def reward_metric(example: DataExample, pred: dspy.Prediction, trace=None) -> float:
    """Metric function for reward model optimization.

    Args:
        example: example to evaluate
        pred: Predicted output from reward model
        trace: Optional trace information

    Returns:
        Score between 0 and 1 based on how close prediction is to expected score
    """
    try:
        predicted_score = parse_quality_score(pred)
        expected_score = example.quality_score

        # Calculate how close the prediction is to expected score
        # Using 1 - absolute_difference to get higher scores for closer predictions
        difference = abs(predicted_score - expected_score)
        accuracy = max(0.0, 1.0 - difference)
        return accuracy

    except Exception as e:
        # Log the error with more detail for debugging
        error_details = traceback.format_exc()
        print(f"Error in reward metric: {e}")
        print(f"Full traceback: {error_details}")
        print(f"Example type: {type(example)}, Pred type: {type(pred)}")

        # For DSPy optimization, returning 0.0 for failed evaluations is appropriate
        # as it indicates the prediction should be scored as poor quality.
        # However, we distinguish between expected parsing errors (which should continue)
        # and unexpected system errors (which might indicate a bug)

        if isinstance(e, (ValueError, KeyError, AttributeError)):
            # These are likely parsing/format errors - return 0.0 and continue
            print(f"Parsing error in reward metric (returning 0.0): {e}")
            return 0.0
        else:
            # Unexpected error - log extensively but still return 0.0 to avoid breaking optimization
            warn(f"UNEXPECTED ERROR type in reward metric: {type(e).__name__}: {e}")
            print(f"Example attributes: {example.model_dump_json()}")
            print(f"Pred attributes: {pred.model_dump_json()}")
            print("Returning 0.0 to continue optimization, but this may indicate a bug")
            return 0.0
