import json
import re
from typing import Type

import anthropic
from pydantic import BaseModel

from aira.config import config
from aira.types import ContentT

# TODO: handle transient anthropic API errors

BaseModelT = Type[BaseModel]


def get_completion(source_content: ContentT, prompt: str) -> str:
    """Get completion from AI model.

    Args:
        source_content: Normalized content to process
        prompt: Prompt template for the model

    Returns:
        Raw completion text from the model
    """
    client = anthropic.Anthropic()
    # Construct the message content with source content and prompt
    content = [source_content, {"type": "text", "text": prompt}]

    response = client.messages.create(
        model=config.model_name,
        max_tokens=config.max_tokens,
        messages=[{"role": "user", "content": content}],
    )
    return response.content[0].text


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
