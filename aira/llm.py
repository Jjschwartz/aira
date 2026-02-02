"""LLM interface module for AIRA.

This module provides functions for interacting with LLM providers
through the provider registry.
"""

import json
import re
from typing import Iterator, TypeVar

from pydantic import BaseModel

from aira.config import config
from aira.content.types import ParsedSource
from aira.providers import get_provider

T = TypeVar("T", bound=BaseModel)


def get_completion(source_content: ParsedSource, system_prompt: str) -> str:
    """Get completion from AI model.

    Args:
        source_content: Parsed source content to process
        system_prompt: System prompt for the model

    Returns:
        Raw completion text from the model
    """
    provider = get_provider(model_name=config.model_name)
    return provider.get_completion(
        source=source_content,
        system_prompt=system_prompt,
        max_tokens=config.max_tokens,
        model=config.model_name,
    )


def get_streaming_completion(
    source_content: ParsedSource,
    prompt: str,
    system_prompt: str | None = None,
    conversation_history: list[dict] | None = None,
) -> Iterator[str]:
    """Get streaming completion from AI model for chat functionality.

    Args:
        source_content: Parsed source content to process
        prompt: Current user message
        system_prompt: System prompt to use for the model
        conversation_history: List of previous messages in conversation

    Yields:
        Text chunks from the streaming response
    """
    provider = get_provider(model_name=config.model_name)
    yield from provider.get_streaming_completion(
        source=source_content,
        prompt=prompt,
        system_prompt=system_prompt,
        conversation_history=conversation_history,
        max_tokens=config.max_tokens,
        model=config.model_name,
    )


def parse_completion_with_schema(completion: str, schema: type[T]) -> T:
    """Parse the completion with a schema.

    Args:
        completion: Raw completion text from AI model
        schema: Pydantic model to parse the completion with

    Returns:
        parsed completion
    """
    try:
        json_str = parse_json_block(completion)
        return schema.model_validate_json(json_str)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"JSON parsing error: {e}\nRaw JSON: {json_str}\nFull completion: {completion}"
        )
    except Exception as e:
        raise ValueError(f"Parsing error: {e}\nFull completion: {completion}")


def parse_thinking_from_completion(completion: str) -> str | None:
    """Extract thinking from the completion.

    Args:
        completion: Raw completion text from AI model
    """
    matches = re.findall(r"<thinking>(.*?)</thinking>", completion, re.DOTALL)
    if not matches:
        return None
    return matches[0].strip()


def parse_json_block(text: str) -> str:
    """Parse the outermost ```json block from a string, handling nested ``` blocks.

    Args:
        text: Input text that may contain ```json blocks and <thinking> tags

    Returns:
        The content inside the outermost ```json block (without the markers)

    Raises:
        ValueError: If no ```json block found, multiple top-level blocks, or unclosed block
    """
    # First, remove all <thinking> content to avoid parsing JSON blocks inside them
    text_without_thinking = re.sub(
        r"<thinking>.*?</thinking>", "", text, flags=re.DOTALL
    )

    # Find the first ```json occurrence outside of thinking tags
    start_idx = text_without_thinking.find("```json")
    if start_idx == -1:
        raise ValueError("No ```json block found in the input text")

    start_idx += len("```json")
    if start_idx < len(text) and text_without_thinking[start_idx] == "\n":
        start_idx += 1

    # Content from ```json onwards
    block_content = text_without_thinking[start_idx:]

    # Work backwards from end of original content to find the closing ```
    closing_idx = -1
    for i in range(len(block_content) - 3, -1, -1):
        if block_content[i : i + 3] == "```":
            # Make sure this ``` is on its own line
            if i == 0 or block_content[i - 1] == "\n":
                closing_idx = i
                break

    if closing_idx == -1:
        raise ValueError(
            "Unclosed ```json block - no matching closing ``` found in original text"
        )

    if (
        closing_idx > 0
        and block_content[closing_idx - 1] == "\n"
        and len(block_content[closing_idx:]) == 0
    ):
        closing_idx -= 1

    return block_content[:closing_idx]
