"""Core tagging functions for generating tags from articles."""

from typing import List

from aira.types import ContentT


def extract_tags(source_content: ContentT, model_name: str) -> List[str]:
    """Extract relevant tags from content.
    
    This function will analyze the content and extract relevant tags
    that can be used for categorization and organization.
    
    Args:
        source_content: Normalized content from ingestion
        model_name: Name of the AI model to use for tag extraction
        
    Returns:
        List of extracted tags
        
    Raises:
        NotImplementedError: This function is not yet implemented
    """
    raise NotImplementedError("Tag extraction functionality is not yet implemented")


def get_tag_prompt_template() -> str:
    """Generate the prompt template for tag extraction.
    
    Returns:
        Prompt template string for AI model
    """
    return """Please analyze the provided content and extract relevant tags that would help categorize and organize this research paper or article.

Focus on:
1. Research domains and fields
2. Methodologies and techniques used
3. Key concepts and topics
4. Application areas
5. Technical approaches

Return 5-10 relevant tags as a comma-separated list.
"""


def generate_tags(source: str) -> List[str]:
    """High-level function to generate tags from source.
    
    Args:
        source: Source to analyze (URL or file path)
        
    Returns:
        List of generated tags
        
    Raises:
        NotImplementedError: This function is not yet implemented
    """
    raise NotImplementedError("Tag generation functionality is not yet implemented")