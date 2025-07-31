"""Shared data types for AIRA."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

# Type alias for content that can be passed to LLM
ContentT = dict[str, str | dict[str, str]]
SourceType = Literal["url", "file"]


class Article(BaseModel):
    """Unified data model for article with metadata, summary, and tags."""

    title: str = Field(..., description="The title of the paper or article")
    author: str = Field(..., description="Comma-separated list of authors")
    year: int = Field(..., description="Year of publication")
    paper_url: Optional[str] = Field(
        None, description="URL link to the original paper or blog"
    )
    date_added: str = Field(
        default_factory=lambda: datetime.now().strftime("%Y-%m-%d"),
        description="Date when the summary was added by AIRA",
    )
    summary: str = Field(
        ..., description="Summary of the paper at a kindergarten reading level"
    )
    tags: list[str] = Field(..., description="List of tags for the paper")

    @property
    def author_year_title(self) -> str:
        """Generate a formatted string with author, year, and title."""
        author = ""
        if self.author:
            all_authors = self.author.split(",")
            author = all_authors[0].split(" ")[-1]
            if len(all_authors) > 1:
                author += " et al"
        year = f"({self.year})" if self.year else ""
        title = self.title or ""
        return f"{author} {year} {title}"
