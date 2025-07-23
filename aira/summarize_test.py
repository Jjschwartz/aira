import pytest
from aira.llm import parse_completion_with_schema
from aira.types import ArticleSummary


EXAMPLE_SUMMARY_COMPLETION = """Here is the requested summary:

```json
{
  "summary": "This paper is about teaching computers to be better at grading other computers' work. Usually, people have to grade the computers' work, which takes a lot of time. These scientists found a way for computers to learn to grade without people's help. They did this by having the computer make up its own questions and answers to practice grading. After practicing a lot, the computer got really good at grading - even better than some of the best grading computers that learned from people! This new way of teaching computers to grade could help make computers smarter and better at following instructions."
}
```
"""


def test_parse_article_summary_good():
    """Test parsing valid ArticleSummary from completion."""
    summary = parse_completion_with_schema(EXAMPLE_SUMMARY_COMPLETION, ArticleSummary)
    assert isinstance(summary, ArticleSummary)
    assert "teaching computers to be better at grading" in summary.summary
    assert len(summary.summary) > 50  # Should be substantial content


def test_parse_article_summary_bad():
    """Test error handling for invalid JSON in completion."""
    # Malformed JSON
    completion = """Here is the requested summary:
    
    ```json
    {
      "summary": "Some summary"
      "extra_field": "not allowed"  // Missing comma and extra field
    }
    ```
    """
    with pytest.raises(ValueError, match="JSON parsing error"):
        parse_completion_with_schema(completion, ArticleSummary)