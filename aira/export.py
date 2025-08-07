from aira.types import Article

# PAPER SUMMARY TEMPLATE copied here from the template file so we can use easy
# string formatting to insert the metadata and summary
PAPER_SUMMARY_TEMPLATE = """---
paperAddedDate: {date_added}
paperSkimmedDate: 
paperReadDate: 
paperReadMinutes:
paperSource: {source}
tags: 
{tags}
---
{links}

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
    if article.links:
        for link in article.links:
            links.append(f"[{link.type}]({link.url})")
    link_line = " ".join(links)

    tags_list = "\n".join([f"  - {tag}" for tag in article.tags])

    return PAPER_SUMMARY_TEMPLATE.format(
        date_added=article.date_added,
        source=article.paper_url,
        links=link_line,
        tags=tags_list,
        summary=article.summary,
    )


def format_title(title: str) -> str:
    """Format title to be used in the markdown file.

    Args:
        title: Title of the paper
    """
    # obsidian doesn't support ':' in file names,
    # so we need to replace them with '-' making sure to handle spaces so we get "x - y"
    formatted_title = title.replace(" : ", " - ")
    formatted_title = formatted_title.replace(": ", " - ")
    # fallback in case of something like "x:y", replace with "x-y"
    formatted_title = formatted_title.replace(":", "-")
    return formatted_title
