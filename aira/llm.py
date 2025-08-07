import json
import re
from typing import Iterator, Type

import anthropic
from pydantic import BaseModel

from aira.config import config
from aira.types import ContentT

# TODO: handle transient anthropic API errors

BaseModelT = Type[BaseModel]


def get_completion(source_content: ContentT, system_prompt: str) -> str:
    """Get completion from AI model.

    Args:
        source_content: Normalized content to process
        system_prompt: System prompt for the model

    Returns:
        Raw completion text from the model
    """
    client = anthropic.Anthropic()

    response = client.messages.create(
        max_tokens=config.max_tokens,
        system=[{"type": "text", "text": system_prompt}],
        messages=[{"role": "user", "content": [source_content]}],
        model=config.model_name,
    )
    return response.content[0].text


def get_streaming_completion(
    source_content: ContentT,
    prompt: str,
    system_prompt: str | None = None,
    conversation_history: list[dict] | None = None,
) -> Iterator[str]:
    """Get streaming completion from AI model for chat functionality.

    Args:
        source_content: Normalized content to process
        prompt: Current user message
        system_prompt: System prompt to use for the model
        conversation_history: List of previous messages in conversation

    Yields:
        Text chunks from the streaming response
    """
    client = anthropic.Anthropic()

    # Build messages from conversation history
    messages = []
    if conversation_history:
        messages.extend(conversation_history)

    # Add current message with source content and user prompt
    content = [source_content, {"type": "text", "text": prompt}]
    messages.append({"role": "user", "content": content})

    response = client.messages.create(
        max_tokens=config.max_tokens,
        messages=messages,
        model=config.model_name,
        system=system_prompt,
        stream=True,
    )

    for chunk in response:
        if chunk.type == "content_block_delta" and hasattr(chunk.delta, "text"):
            yield chunk.delta.text


def parse_thinking_from_completion(completion: str) -> str | None:
    """Extract thinking from the completion.

    Args:
        completion: Raw completion text from AI model
    """
    matches = re.findall(r"<thinking>(.*?)</thinking>", completion, re.DOTALL)
    if not matches:
        return None
    return matches[0].strip()


def parse_json_from_completion(completion: str) -> str:
    """Extract JSON from ```json blocks in the completion.

    Args:
        completion: Raw completion text from AI model

    Returns:
        Extracted JSON string

    Raises:
        ValueError: If no JSON blocks are found
    """
    json_pattern = r"```json\s*(.*?)\s*```"
    matches = re.findall(json_pattern, completion, re.DOTALL)

    if not matches:
        raise ValueError(
            f"Unable to find JSON block in completion. Expected ```json blocks.\nFull completion={completion}."
        )

    return matches[0].strip()


def parse_completion_with_schema(completion: str, schema: BaseModelT) -> BaseModelT:
    """Parse the completion with a schema.

    Args:
        completion: Raw completion text from AI model
        schema: Pydantic model to parse the completion with

    Returns:
        parsed completion
    """
    try:
        json_str = parse_json_from_completion(completion)
        return schema.model_validate_json(json_str)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"JSON parsing error: {e}\nRaw JSON: {json_str}\nFull completion: {completion}"
        )
    except Exception as e:
        raise ValueError(f"Parsing error: {e}\nFull completion: {completion}")
