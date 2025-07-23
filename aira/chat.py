"""Core chat functions for interactive discussion of articles."""

from typing import Any, Dict, List

from aira.types import ContentT


def chat(source: str) -> None:
    """Start an interactive chat session about the source.

    This function will start an interactive chat mode where users can
    ask questions and discuss the content with an AI assistant.

    Args:
        source: Source to chat about (URL or file path)

    """
    raise NotImplementedError("Interactive chat functionality is not yet implemented")


def get_chat_system_prompt() -> str:
    """Generate the system prompt for chat mode."""
    return """You are an AI research assistant helping to discuss and analyze an academic paper or research article.

Your role is to:
1. Answer questions about the content
2. Explain complex concepts in simple terms
3. Help identify key insights and implications
4. Suggest related research directions
5. Clarify methodology and results

Please be helpful, accurate, and cite specific parts of the content when relevant.
"""
