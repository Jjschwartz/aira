"""Core ingestion functions for processing various source types."""

import json
import time
from datetime import datetime
from typing import get_args

import click

from aira.config import config
from aira.content.types import ParsedSource
from aira.export import format_title, format_to_markdown
from aira.llm import get_completion, parse_completion_with_schema
from aira.source_handlers import parse_source
from aira.types import Article, GeneratedArticleData, LinkType


def ingest_source(
    source: str,
    overwrite_existing: bool = False,
) -> None:
    """Ingest content from a source.

    This is the main entry point for ingesting content from various sources.
    It will read the content from the source, extract all article information
    (metadata, summary, and tags), and write to a file.

    Args:
        source: The source to ingest (URL or file path)
        overwrite_existing: Whether to overwrite existing files

    Raises:
        ValueError: If source type cannot be determined or handled
        RuntimeError: If processing fails
    """
    time_start = time.time()
    click.echo(f"Ingesting content from source: {source}")
    source_content = parse_source(source)

    click.echo("Extracting article information (metadata, summary, tags)...")
    article = process_content(source, source_content)

    # Add the read-later tag to the generated tags
    final_tags = [config.read_later_tag] + article.tags
    article.tags = final_tags

    click.secho(
        f"Successfully extracted article: {article.author_year_title}", fg="green"
    )

    formatted_title = format_title(article.author_year_title)
    output_path = config.output_directory / f"{formatted_title}.md"
    if output_path.exists() and not overwrite_existing:
        click.secho(
            f"File already exists: {output_path}. Skipping... (use --overwrite to overwrite)",
            fg="yellow",
        )
        return

    click.echo("Generating markdown output...")
    md_output = format_to_markdown(article)

    click.echo(f"Writing markdown output to file to '{output_path}'")
    output_path.write_text(md_output)

    time_taken = time.time() - time_start
    click.secho(f"Successfully ingested {source=} in {time_taken:.2f}s", fg="green")


def get_extract_article_system_prompt() -> str:
    """Generate the unified system prompt for extracting metadata, summary, and tags."""
    schema = GeneratedArticleData.model_json_schema()
    link_types = " | ".join([f"'{link_type}'" for link_type in get_args(LinkType)])

    return f""""You are an expert academic research analyst tasked with processing and analyzing research papers to extract comprehensive metadata and generate structured summaries.

Given a source URL/identifier and the full content of an academic paper or blog post, you must:

1. **Analyze the paper systematically**: Read through the entire content to understand the research domain, methodology, contributions, and significance.
2. **Extract bibliographic metadata**: Identify and extract the paper's title, complete author list (comma-separated), and publication year from the content.
3. **Generate step-by-step reasoning**: Provide a clear reasoning process that demonstrates your understanding of the paper's core contributions, technical approach, experimental methodology, and broader implications in the field.
4. **Create a comprehensive summary**: Write a well-structured markdown-formatted summary that includes:
   - Clear section headers and organization
   - The main problem being addressed
   - Key technical contributions and innovations
   - Methodology and experimental approach
   - Major findings and results
   - Significance and implications for the field
   - Proper formatting with bullet points, numbered lists, and emphasis where appropriate
5. **Generate relevant tags**: Create a list of specific, descriptive tags that capture:
   - The research domain and subfields
   - Technical methods and approaches used
   - Key concepts and terminology
   - Application areas
   - Broader research themes
   
Your analysis should demonstrate deep understanding of the technical content while making it accessible and well-organized. 
Focus on accuracy, completeness, and clarity in presenting the research contributions and their significance within the broader academic context.

## Formatting instructions:
    
Please extract the following information from the provided content and return it as a JSON object in ```json blocks.

Requirements:
1. Title: Use Camel case for the title, with capitals used for first letter of most words, except acronyms where full caps is used.
2. Author: Comma-separated list of authors
3. Year: Year of publication  
4. Summary: Markdown formatted summary of the source content
5. Tags: Select relevant tags from the provided list to categorize this content
6. Links: List any additional relevant links in the paper, including code, website, model weights, blog, or paper. 


## Tag selection guidelines:
Please select from the following list of tags:
{config.valid_tags}

- Please select at least 3 tags and at most 5 tags, noting that selecting both the top level tag and a nested tag is redundant 
(e.g. "ai" and "ai/company/google" are redundant, as "ai" is already part of the nested tag).
- You may add new tags if you think the existing tags do not cover the content, but make sure to be very specific, and ideally use nested tags if applicable.

Tag formatting instructions:
- Use lowercase for tags, e.g. using "ai" instead of "AI", "llm" instead of "LLM", etc.
- Use hyphens for tags with multiple words, e.g. "ai-agent" instead of "AI Agent" and "machine-learning" instead of "Machine Learning"
- Always prefer the acronym for tags where there is a common acronym, e.g. "llm" instead of "large language model", "ai" instead of "artificial intelligence", etc.
- Use nested tags for more specific categorization, e.g. "ai/company/google" instead of "google", "llm/post-training" instead of "post-training", etc.


## Link selection guidelines:
The links section is optional, and should only be used if there are links in the paper or source that contain additional information published by the authors.

- Please select from the following list of link types: {link_types}
- If there are no relevant links, please do not include the links section or return None or an empty list.
- Examples of types of links include:
    - link to repo with code for the paper: `{{"type": "code", "url": "https://github.com/owner/repo"}}`
    - link to website associated with the paper: `{{"type": "website", "url": "https://www.website.com"}}`
    - link to model weights: `{{"type": "model-weights", "url": "https://huggingface.co/model/weights"}}`
    - link to blog post associated with the paper: `{{"type": "blog", "url": "https://www.blog.com/post"}}`
    - link to paper associated with a blog or website: `{{"type": "paper", "url": "https://www.paper.com/paper"}}`
- Remember that the links section is optional, and should only be used if there are links in the paper or source that contain additional information published by the authors.


## Summary instructions:
The summary should be markdown formatted and have the following structure:

```markdown
## High Level

---
### What problem is being solved?

<The problem context.>

---
### Why is it interesting and nontrivial?

<Be critical about assumptions, but not too much.>

---
### What they did?

<What they did?>

---
### What they found?

<What they found?>

---
### Paper Assumptions

<Paper assumptions as a list of bullet points>

---
### Broader Connections with Other Work and Thoughts

<Broader connections with other work and thoughts as a list of bullet points>

---
---

## Low Level

<
Add any notes about deeper level details, ideas, concepts, etc in the paper here. This is really only needed for papers I spend a long time working on. 

Some questions to think about.

For theoretical papers:

1.  **How did they prove their lemmas, propositions, theorems?**
2.  **Can I reprove (in spirit) their result from scratch?**
3.  **If I cannot, what piece of intuition am I missing? Does an additional assumptio make it easier?**
4.  **Can I simplify their proof using the tools I know, or prove their main result in a very different way, once I get their intuition?**

For experimental papers:

1.  **How did they implement their algorithm?**
2.  **Can I reimplement their algorithm from scratch?**
3.  **If not, why not, what information/understanding am I missing?**
4.  **Can I simplify their algorithm using tools I know and still reproduce their results?**
>
```

Notes on the markdown summary formatting:
- All the section headers (lines starting with `##` or `###`) should be the same as the ones in the template.
- Each section should be separated by a line break `---`
- The text within each section above (i.e. between the `< >` tags)should be replaced with your summary text, it is just there to say what should be in each section.
- You may use latex for equations with `$` and `$$` blocks, 
- Avoid using markdown code blocks ```<language> ``` in your summary as this will impact the response parsing.


## Output format:
Your output should start with any reasoning within <thinking> tags, followed by a JSON block with the generated article data.

Expected JSON schema for the generated article data:
{json.dumps(schema, indent=2)}

Here is an example of the expected output format:

### Example output start

<thinking>Here is my reasoning process...</thinking>

```json
{{
  "title": "Paper Title Here",
  "author": "First Author, Second Author",
  "year": "2024",
  "summary": "Markdown formatted summary of the document",
  "tags": ["ai", "ai/company/google", "llm/post-training"],
  "links": [
    {{"type": "code", "url": "https://github.com/owner/repo"}},
    {{"type": "website", "url": "https://www.website.com"}},
    {{"type": "model-weights", "url": "https://huggingface.co/model/weights"}},
    {{"type": "blog", "url": "https://www.blog.com/post"}},
    {{"type": "paper", "url": "https://www.paper.com/paper"}}
  ]
}}
```

### Example output end
"""


def process_content(source: str, source_content: ParsedSource) -> Article:
    """Process source.

    Args:
        source: The source URL or file path
        source_content: The normalized content from parse_source

    Returns:
        Article object with all fields populated
    """
    click.echo("Generating article information...")

    click.echo("Generating system prompt...")
    system_prompt = get_extract_article_system_prompt()

    click.echo("Getting completion from LLM...")
    completion = get_completion(
        source_content=source_content, system_prompt=system_prompt
    )

    click.echo("Parsing completion with schema...")
    gen_article = parse_completion_with_schema(completion, GeneratedArticleData)

    return Article(
        title=gen_article.title,
        author=gen_article.author,
        year=gen_article.year,
        paper_url=source,
        date_added=datetime.now().strftime("%Y-%m-%d"),
        summary=gen_article.summary,
        tags=gen_article.tags,
        links=gen_article.links,
    )
