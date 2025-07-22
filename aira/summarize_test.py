import pytest
from aira.summarize import parse_json_from_completion, parse_summary_completion
from aira.types import ArticleSummary


EXAMPLE_COMPLETION = """Here is the requested information:

```json
{
  "title": "Self-Taught Evaluators",
  "author": "Tianlu Wang, Ilia Kulikov, Olga Golovneva, Ping Yu, Weizhe Yuan, Jane Dwivedi-Yu, Richard Yuanzhe Pang, Maryam Fazel-Zarandi, Jason Weston, Xian Li",
  "year": "2024",
  "summary": "This paper is about teaching computers to be better at grading other computers' work. Usually, people have to grade the computers' work, which takes a lot of time. These scientists found a way for computers to learn to grade without people's help. They did this by having the computer make up its own questions and answers to practice grading. After practicing a lot, the computer got really good at grading - even better than some of the best grading computers that learned from people! This new way of teaching computers to grade could help make computers smarter and better at following instructions."
}
```
"""


def test_parse_json_from_completion_good():
    """Test parsing valid JSON from completion."""
    json_str = parse_json_from_completion(EXAMPLE_COMPLETION)
    assert "title" in json_str
    assert "Self-Taught Evaluators" in json_str


def test_parse_json_from_completion_bad():
    """Test error handling for invalid JSON format."""
    # No JSON blocks
    completion = "Here is some text without JSON blocks"
    with pytest.raises(ValueError, match="Unable to find JSON block"):
        parse_json_from_completion(completion)


def test_parse_summary_completion_good():
    """Test parsing valid ArticleSummary from completion."""
    summary = parse_summary_completion(EXAMPLE_COMPLETION)
    assert isinstance(summary, ArticleSummary)
    assert summary.title == "Self-Taught Evaluators"
    assert summary.author == "Tianlu Wang, Ilia Kulikov, Olga Golovneva, Ping Yu, Weizhe Yuan, Jane Dwivedi-Yu, Richard Yuanzhe Pang, Maryam Fazel-Zarandi, Jason Weston, Xian Li"
    assert summary.year == "2024"
    assert "teaching computers to be better at grading" in summary.summary
    assert summary.date_added is not None  # Should be auto-generated


def test_parse_summary_completion_bad():
    """Test error handling for invalid JSON in completion."""
    # Malformed JSON
    completion = """Here is the requested information:
    
    ```json
    {
      "title": "Self-Taught Evaluators",
      "author": "Some Author"
      "year": "2024"  // Missing comma
    }
    ```
    """
    with pytest.raises(ValueError, match="JSON parsing error"):
        parse_summary_completion(completion)


def test_article_summary_author_year_title():
    """Test the author_year_title property."""
    summary = ArticleSummary(
        title="Test Title",
        author="John Doe, Jane Smith",
        year="2024",
        summary="Test summary"
    )
    assert summary.author_year_title == "Doe et al (2024) Test Title"
    
    # Test single author
    summary = ArticleSummary(
        title="Test Title",
        author="John Doe",
        year="2024",
        summary="Test summary"
    )
    assert summary.author_year_title == "Doe (2024) Test Title"
