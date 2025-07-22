"""Core chat functions for interactive discussion of articles."""

from typing import List, Dict, Any

from aira.types import ContentT


def start_chat_session(source_content: ContentT, model_name: str) -> None:
    """Start an interactive chat session about the content.
    
    This function will start an interactive chat mode where users can
    ask questions and discuss the content with an AI assistant.
    
    Args:
        source_content: Normalized content from ingestion
        model_name: Name of the AI model to use for chat
        
    Raises:
        NotImplementedError: This function is not yet implemented
    """
    raise NotImplementedError("Interactive chat functionality is not yet implemented")


def get_chat_system_prompt(source_content: ContentT) -> str:
    """Generate the system prompt for chat mode.
    
    Args:
        source_content: The content to discuss
        
    Returns:
        System prompt string for the AI model
    """
    return """You are an AI research assistant helping to discuss and analyze an academic paper or research article.

Your role is to:
1. Answer questions about the content
2. Explain complex concepts in simple terms
3. Help identify key insights and implications
4. Suggest related research directions
5. Clarify methodology and results

Please be helpful, accurate, and cite specific parts of the content when relevant.
"""


def process_chat_message(message: str, context: List[Dict[str, Any]], source_content: ContentT, model_name: str) -> str:
    """Process a chat message and generate a response.
    
    Args:
        message: User's chat message
        context: Previous chat context/history
        source_content: The content being discussed
        model_name: Name of the AI model to use
        
    Returns:
        AI response to the message
        
    Raises:
        NotImplementedError: This function is not yet implemented
    """
    raise NotImplementedError("Chat message processing is not yet implemented")


def chat_with_article(source: str) -> None:
    """High-level function to start chatting about an article.
    
    Args:
        source: Source to chat about (URL or file path)
        
    Raises:
        NotImplementedError: This function is not yet implemented
    """
    raise NotImplementedError("Article chat functionality is not yet implemented")