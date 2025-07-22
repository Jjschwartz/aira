"""Shared data types for AIRA."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

# Type alias for content that can be passed to LLM
ContentT = dict[str, str | dict[str, str]]


class ArticleSummary(BaseModel):
    """Data model for article summaries."""
    
    title: Optional[str] = Field(None, description="The title of the paper or article")
    author: Optional[str] = Field(None, description="Comma-separated list of authors")
    year: Optional[str] = Field(None, description="Year of publication")
    summary: str = Field(
        ..., description="Summary of the paper at a kindergarten reading level"
    )
    paper_url: Optional[str] = Field(
        None, description="URL link to the original paper or blog"
    )
    date_added: str = Field(
        default_factory=lambda: datetime.now().strftime("%Y-%m-%d"),
        description="Date when the summary was added by AIRA",
    )
    tags: Optional[list[str]] = Field(None, description="List of tags for the paper")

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

    def to_string(self) -> str:
        """Convert to string representation."""
        return f"""Title: {self.title}
Author: {self.author}
Year: {self.year}
Date Added: {self.date_added}
Paper URL: {self.paper_url}

Summary: {self.summary}
"""

    def to_markdown(self) -> str:
        """Convert to markdown format."""
        return f"""{self.author_year_title}

## Summary

{self.summary}
"""

    def to_obsidian_markdown(self) -> str:
        """Convert to Obsidian-formatted markdown."""
        output = ["\n"]
        output.append(f"[[{self.date_added}]]")

        if self.paper_url:
            output.append(f"\n{self.paper_url}")

        if self.tags:
            tag_line = " #".join(self.tags)
            output.append(f"\n{tag_line}")

        output.append("\n## Summary\n")
        output.append(self.summary)
        return "\n".join(output)