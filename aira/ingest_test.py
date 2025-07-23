import pytest
from aira.llm import parse_completion_with_schema
from aira.types import Article


EXAMPLE_ARTICLE_COMPLETION = """Here is the extracted article:

```json
{
  "title": "Self-Taught Evaluators",
  "author": "Tianlu Wang, Ilia Kulikov, Olga Golovneva, Ping Yu, Weizhe Yuan, Jane Dwivedi-Yu, Richard Yuanzhe Pang, Maryam Fazel-Zarandi, Jason Weston, Xian Li",
  "year": "2024",
  "summary": "This paper is about teaching computers to be better at grading other computers' work.",
  "tags": ["llm", "llm/evaluation", "ai/safety"]
}
```
"""


def test_parse_article_good():
    """Test parsing valid Article from completion."""
    article = parse_completion_with_schema(EXAMPLE_ARTICLE_COMPLETION, Article)
    assert isinstance(article, Article)
    assert article.title == "Self-Taught Evaluators"
    assert (
        article.author
        == "Tianlu Wang, Ilia Kulikov, Olga Golovneva, Ping Yu, Weizhe Yuan, Jane Dwivedi-Yu, Richard Yuanzhe Pang, Maryam Fazel-Zarandi, Jason Weston, Xian Li"
    )
    assert article.year == "2024"
    assert "teaching computers to be better at grading" in article.summary
    assert article.tags == ["llm", "llm/evaluation", "ai/safety"]
    assert article.date_added is not None  # Should be auto-generated
    assert article.paper_url is None  # Not set in completion


def test_parse_article_bad():
    """Test error handling for invalid JSON in completion."""
    # Malformed JSON
    completion = """Here is the extracted article:
    
    ```json
    {
      "title": "Some Title",
      "summary": "Some summary"
      "tags": ["tag1"]  // Missing comma
    }
    ```
    """
    with pytest.raises(ValueError, match="Parsing error"):
        parse_completion_with_schema(completion, Article)


def test_article_author_year_title():
    """Test the author_year_title property."""
    # Test multiple authors
    article = Article(
        title="Test Title",
        author="John Doe, Jane Smith",
        year="2024",
        summary="Test summary",
        tags=["test"],
    )
    assert article.author_year_title == "Doe et al (2024) Test Title"

    # Test single author
    article = Article(
        title="Test Title",
        author="John Doe",
        year="2024",
        summary="Test summary",
        tags=["test"],
    )
    assert article.author_year_title == "Doe (2024) Test Title"

    # Test missing fields
    article = Article(summary="Test summary", tags=["test"])
    assert article.author_year_title == "  "  # Empty string for missing fields


def test_article_required_and_optional_fields():
    """Test that summary and tags are required, metadata fields are optional."""
    # Should work with required fields
    article = Article(summary="Test summary", tags=["test"])
    assert article.summary == "Test summary"
    assert article.tags == ["test"]
    assert article.title is None
    assert article.author is None
    assert article.year is None
    assert article.paper_url is None
    assert article.date_added is not None  # Should be auto-generated
