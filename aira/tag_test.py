import pytest
from aira.llm import parse_completion_with_schema
from aira.types import ArticleTags


EXAMPLE_TAGS_COMPLETION = """Here are the generated tags:

```json
{
  "tags": ["machine learning", "evaluation", "self-supervised learning", "language models", "AI safety", "automated assessment"]
}
```
"""


def test_parse_article_tags_good():
    """Test parsing valid ArticleTags from completion."""
    tags = parse_completion_with_schema(EXAMPLE_TAGS_COMPLETION, ArticleTags)
    assert isinstance(tags, ArticleTags)
    assert isinstance(tags.tags, list)
    assert len(tags.tags) == 6
    assert "machine learning" in tags.tags
    assert "evaluation" in tags.tags
    assert "AI safety" in tags.tags


def test_parse_article_tags_bad():
    """Test error handling for invalid JSON in completion."""
    # Malformed JSON
    completion = """Here are the generated tags:
    
    ```json
    {
      "tags": ["tag1", "tag2"
      "extra_field": "not allowed"  // Missing closing bracket and extra field
    }
    ```
    """
    with pytest.raises(ValueError, match="JSON parsing error"):
        parse_completion_with_schema(completion, ArticleTags)


def test_article_tags_empty_list():
    """Test ArticleTags with empty tag list."""
    tags = ArticleTags(tags=[])
    assert isinstance(tags.tags, list)
    assert len(tags.tags) == 0


def test_article_tags_single_tag():
    """Test ArticleTags with single tag."""
    tags = ArticleTags(tags=["single-tag"])
    assert isinstance(tags.tags, list)
    assert len(tags.tags) == 1
    assert tags.tags[0] == "single-tag"