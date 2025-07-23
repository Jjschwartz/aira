from aira.types import ArticleMetadata, ArticleSummary, ArticleTags

# TODO: add nice formatting of paper links using [title](url)


def format_to_markdown(
    metadata: ArticleMetadata,
    summary: ArticleSummary | None = None,
    tags: ArticleTags | None = None,
) -> str:
    """Export article data to a markdown file."""
    output = ["\n"]
    output.append(f"[[{metadata.date_added}]]")

    if metadata.paper_url:
        output.append(f"\n[paper]({metadata.paper_url})")

    if tags:
        tag_line = " #".join(tags.tags)
        output.append(f"\n{tag_line}")

    if summary:
        output.append(f"\n## Summary\n{summary.summary}")

    return "\n".join(output)
