import pytest
from aira.llm import parse_completion_with_schema
from aira.types import ArticleMetadata


EXAMPLE_METADATA_COMPLETION = """Here is the extracted metadata:

```json
{
  "title": "Self-Taught Evaluators",
  "author": "Tianlu Wang, Ilia Kulikov, Olga Golovneva, Ping Yu, Weizhe Yuan, Jane Dwivedi-Yu, Richard Yuanzhe Pang, Maryam Fazel-Zarandi, Jason Weston, Xian Li",
  "year": "2024"
}
```
"""


def test_parse_article_metadata_good():
    """Test parsing valid ArticleMetadata from completion."""
    metadata = parse_completion_with_schema(EXAMPLE_METADATA_COMPLETION, ArticleMetadata)
    assert isinstance(metadata, ArticleMetadata)
    assert metadata.title == "Self-Taught Evaluators"
    assert metadata.author == "Tianlu Wang, Ilia Kulikov, Olga Golovneva, Ping Yu, Weizhe Yuan, Jane Dwivedi-Yu, Richard Yuanzhe Pang, Maryam Fazel-Zarandi, Jason Weston, Xian Li"
    assert metadata.year == "2024"
    assert metadata.date_added is not None  # Should be auto-generated
    assert metadata.paper_url is None  # Not set in completion


def test_parse_article_metadata_bad():
    """Test error handling for invalid JSON in completion."""
    # Malformed JSON
    completion = """Here is the extracted metadata:
    
    ```json
    {
      "title": "Some Title"
      "author": "Some Author"  // Missing comma
    }
    ```
    """
    with pytest.raises(ValueError, match="JSON parsing error"):
        parse_completion_with_schema(completion, ArticleMetadata)


def test_article_metadata_author_year_title():
    """Test the author_year_title property."""
    # Test multiple authors
    metadata = ArticleMetadata(
        title="Test Title",
        author="John Doe, Jane Smith",
        year="2024"
    )
    assert metadata.author_year_title == "Doe et al (2024) Test Title"
    
    # Test single author
    metadata = ArticleMetadata(
        title="Test Title",
        author="John Doe",
        year="2024"
    )
    assert metadata.author_year_title == "Doe (2024) Test Title"
    
    # Test missing fields
    metadata = ArticleMetadata()
    assert metadata.author_year_title == "  "  # Empty string for missing fields


def test_article_metadata_optional_fields():
    """Test that all fields are optional and have proper defaults."""
    metadata = ArticleMetadata()
    assert metadata.title is None
    assert metadata.author is None
    assert metadata.year is None
    assert metadata.paper_url is None
    assert metadata.date_added is not None  # Should be auto-generated