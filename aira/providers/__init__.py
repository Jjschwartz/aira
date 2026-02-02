"""LLM providers for AIRA."""

from aira.providers.claude import ClaudeProvider
from aira.providers.gemini import GeminiProvider
from aira.providers.openai import OpenAIProvider
from aira.providers.registry import get_provider as get_provider
from aira.providers.registry import register_provider

# Register all providers
register_provider("claude", ClaudeProvider)
register_provider("openai", OpenAIProvider)
register_provider("gemini", GeminiProvider)
