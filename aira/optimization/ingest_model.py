"""DSPy ingest model for generating structured article summaries."""

import json
from datetime import datetime
from typing import Any, Callable
from warnings import warn

import dspy

from aira.export import format_title, format_to_markdown
from aira.optimization.dataset import DataExample
from aira.optimization.reward_model import RewardModel, parse_quality_score
from aira.types import Article


class IngestSignature(dspy.Signature):
    """Signature for the complete AIRA ingest process."""

    source: str = dspy.InputField(desc="URL to paper or article")
    source_content: str = dspy.InputField(desc="Content of the original source")
    title: str = dspy.OutputField(desc="Title of the paper or article")
    author: str = dspy.OutputField(desc="Comma-separated list of authors")
    year: int = dspy.OutputField(desc="Year of the publication")
    summary: str = dspy.OutputField(desc="Markdown formatted summary of the document")
    tags: list[str] = dspy.OutputField(desc="List of tags for the paper or article")


class IngestModel(dspy.Module):
    """DSPy module for the complete ingest process.

    This model takes source content and generates a complete article
    with metadata, summary, and tags in a single step.
    """

    def __init__(self):
        super().__init__()
        self.generate = dspy.ChainOfThought(IngestSignature)

    def forward(self, source: str, source_content: str) -> dspy.Prediction:
        """Generate complete article from source content."""
        return self.generate(source=source, source_content=source_content)


def parse_article_from_prediction(prediction: dspy.Prediction, source: str) -> Article:
    """Parse Article object from DSPy prediction."""
    title = prediction.title
    author = prediction.author
    year = prediction.year
    summary = prediction.summary
    tags = prediction.tags

    date_added = datetime.now().strftime("%Y-%m-%d")

    return Article(
        title=title,
        author=author,
        year=year,
        paper_url=source,
        date_added=date_added,
        summary=summary,
        tags=tags,
    )


def create_ingest_metric(
    reward_model: RewardModel,
) -> Callable[[DataExample, dspy.Prediction, Any], float]:
    """Create a metric function for ingest model optimization."""

    def ingest_metric(example: DataExample, pred: dspy.Prediction, trace=None):
        """Metric function for ingest model optimization.

        Args:
            example: Expected output (DataExample with expected markdown)
            pred: Predicted output from ingest model
            trace: Optional trace information

        Returns:
            Quality score from reward model
        """
        try:
            source = example.source
            article = parse_article_from_prediction(pred, source)
            formatted_title = format_title(article.title)
            md_output = format_to_markdown(article)

            reward_pred = reward_model(
                source=source,
                source_content=example.source_content,
                title=formatted_title,
                tags=article.tags,
                content=md_output,
            )
            quality_score = parse_quality_score(reward_pred)
            return quality_score
        except Exception as e:
            # Log the error with more detail for debugging
            import traceback

            error_details = traceback.format_exc()
            print(f"Error in ingest metric: {e}")
            print(f"Full traceback: {error_details}")
            print(f"Gold type: {type(example)}, Pred type: {type(pred)}")

            # For DSPy optimization, returning 0.0 for failed evaluations is appropriate
            # as it indicates the prediction should be scored as poor quality.
            # However, we distinguish between expected parsing errors (which should continue)
            # and unexpected system errors (which might indicate a bug)

            if isinstance(
                e, (ValueError, KeyError, AttributeError, json.JSONDecodeError)
            ):
                # These are likely parsing/format errors - return 0.0 and continue
                print(f"Parsing error in ingest metric (returning 0.0): {e}")
                return 0.0
            else:
                # Unexpected error - log extensively but still return 0.0 to avoid breaking optimization
                warn(f"UNEXPECTED ERROR type in ingest metric: {type(e).__name__}: {e}")
                print(f"Example attributes: {example.model_dump_json()}")
                print(f"Pred attributes: {pred.model_dump_json()}")
                print(
                    "Returning 0.0 to continue optimization, but this may indicate a bug"
                )
                return 0.0

    return ingest_metric
