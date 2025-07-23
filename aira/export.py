from aira.types import Article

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


def format_to_markdown(article: Article) -> str:
    """Export article data to a markdown file.

    Args:
        article: Article object with all required fields
    """
    links = []
    if article.paper_url:
        links.append(f"[paper]({article.paper_url})")
    link_line = " ".join(links)

    tag_line = " ".join([f"#{tag}" for tag in article.tags])

    return PAPER_SUMMARY_TEMPLATE.format(
        date_added=article.date_added,
        links=link_line,
        tags=tag_line,
        summary=article.summary,
    )
