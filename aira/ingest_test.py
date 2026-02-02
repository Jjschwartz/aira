import pytest

from aira.llm import parse_completion_with_schema
from aira.types import Article, GeneratedArticleData, Link


EXAMPLE_ARTICLE_COMPLETION = """Here is the extracted article:

```json
{
  "title": "Self-Taught Evaluators",
  "author": "Tianlu Wang, Ilia Kulikov, Olga Golovneva, Ping Yu, Weizhe Yuan, Jane Dwivedi-Yu, Richard Yuanzhe Pang, Maryam Fazel-Zarandi, Jason Weston, Xian Li",
  "year": 2024,
  "summary": "This paper is about teaching computers to be better at grading other computers' work.",
  "tags": ["llm", "llm/evaluation", "ai/safety"]
}
```
"""


def test_parse_generated_article_data_good():
    """Test parsing valid GeneratedArticleData from completion."""
    article = parse_completion_with_schema(
        EXAMPLE_ARTICLE_COMPLETION, GeneratedArticleData
    )
    assert isinstance(article, GeneratedArticleData)
    assert article.title == "Self-Taught Evaluators"
    assert (
        article.author
        == "Tianlu Wang, Ilia Kulikov, Olga Golovneva, Ping Yu, Weizhe Yuan, Jane Dwivedi-Yu, Richard Yuanzhe Pang, Maryam Fazel-Zarandi, Jason Weston, Xian Li"
    )
    assert article.year == 2024
    assert "teaching computers to be better at grading" in article.summary
    assert article.tags == ["llm", "llm/evaluation", "ai/safety"]
    assert article.links is None  # Optional field not provided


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
        parse_completion_with_schema(completion, GeneratedArticleData)


def test_article_author_year_title():
    """Test the author_year_title property."""
    # Test multiple authors
    article = Article(
        title="Test Title",
        author="John Doe, Jane Smith",
        year=2024,
        paper_url="https://example.com/paper.pdf",
        summary="Test summary",
        tags=["test"],
    )
    assert article.author_year_title == "Doe et al (2024) Test Title"

    # Test single author
    article = Article(
        title="Test Title",
        author="John Doe",
        year=2024,
        paper_url="https://example.com/paper.pdf",
        summary="Test summary",
        tags=["test"],
    )
    assert article.author_year_title == "Doe (2024) Test Title"


def test_article_has_all_required_fields():
    """Test that Article requires all fields except links and date_added."""
    # Should work with all required fields
    article = Article(
        title="Test Title",
        author="Test Author",
        year=2024,
        paper_url="https://example.com/paper.pdf",
        summary="Test summary",
        tags=["test"],
    )
    assert article.title == "Test Title"
    assert article.author == "Test Author"
    assert article.year == 2024
    assert article.paper_url == "https://example.com/paper.pdf"
    assert article.summary == "Test summary"
    assert article.tags == ["test"]
    assert article.date_added is not None  # Auto-generated
    assert article.links is None  # Optional field


def test_article_with_links():
    """Test Article with optional links field."""
    article = Article(
        title="Test Title",
        author="Test Author",
        year=2024,
        paper_url="https://example.com/paper.pdf",
        summary="Test summary",
        tags=["test"],
        links=[Link(url="https://github.com/test/repo", type="code")],
    )
    assert article.links is not None
    assert len(article.links) == 1
    assert article.links[0].url == "https://github.com/test/repo"
    assert article.links[0].type == "code"
