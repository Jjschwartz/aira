from aira.types import ArticleMetadata, ArticleSummary, ArticleTags

# PAPER SUMMARY TEMPLATE copied here from the template file so we can use easy
# string formatting to insert the metadata and summary
PAPER_SUMMARY_TEMPLATE = """---
paperAddedDate: {date_added}
paperSkimmedDate: 
paperReadDate: 
paperReadMinutes:
---

{links}

{tags}

## High Level

---
### What problem is being solved?

The problem context.
..

---
### Why is it interesting and nontrivial?

Be critical about assumptions, but not too much.

..

---
### What they did?

..

---
### What they found?

...

---
### Paper Assumptions

..


---
### Broader Connections with Other Work and Thoughts

..

---
---

## Low Level

Add any notes about deeper level details, ideas, concepts, etc in the paper here. This is really only needed for papers I spend a long time working on. See [[reading_papers]] for some questions to think about.


---
---

## AI Summary

{summary}

"""


def format_to_markdown(
    metadata: ArticleMetadata,
    summary: ArticleSummary | None = None,
    tags: ArticleTags | None = None,
) -> str:
    """Export article data to a markdown file."""
    links = []
    if metadata.paper_url:
        links.append(f"[paper]({metadata.paper_url})")
    link_line = " ".join(links)

    tag_line = ""
    if tags:
        tag_line = " ".join([f"#{tag}" for tag in tags.tags])

    return PAPER_SUMMARY_TEMPLATE.format(
        date_added=metadata.date_added,
        links=link_line,
        tags=tag_line,
        summary=summary.summary if summary else "None",
    )
