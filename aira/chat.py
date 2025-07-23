"""Core chat functions for interactive discussion of articles."""

from rich.console import Console
from rich.live import Live
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt

from aira.llm import get_streaming_completion
from aira.source_handlers import parse_source


def chat_source(source: str) -> None:
    """Start an interactive chat session about the source.

    This function will start an interactive chat mode where users can
    ask questions and discuss the content with an AI assistant.

    Args:
        source: Source to chat about (URL or file path)

    """
    console = Console()

    try:
        source_content = parse_source(source)
    except Exception as e:
        console.print(f"[red]Error processing source: {e}[/red]")
        return

    console.print(
        Panel.fit(
            "[bold blue]AIRA Chat Mode[/bold blue]\n"
            f"📄 Source: {source}\n"
            "💬 Ask questions about the content, or type 'quit' to exit",
            border_style="blue",
        )
    )

    conversation_history = []

    system_prompt = get_chat_system_prompt()
    conversation_history.append(
        {"role": "assistant", "content": [{"type": "text", "text": system_prompt}]}
    )

    while True:
        try:
            user_input = Prompt.ask(
                "\n[bold green]You[/bold green]",
                default="",
                show_default=False,
                show_choices=False,
            )
            if not user_input or user_input.lower() in ["quit", "exit", "q"]:
                console.print("\n[dim]Goodbye![/dim]")
                break

        except KeyboardInterrupt:
            console.print("\n[dim]Goodbye![/dim]")
            break

        # Show AI response with streaming
        console.print("\n[bold blue]AI Assistant[/bold blue]")

        response_text = ""
        with Live(console=console, refresh_per_second=10) as live:
            for chunk in get_streaming_completion(
                source_content, user_input, conversation_history
            ):
                response_text += chunk
                # Update display with current response
                live.update(Markdown(response_text))

        # Add exchange to conversation history
        conversation_history.append(
            {"role": "user", "content": [{"type": "text", "text": user_input}]}
        )
        conversation_history.append(
            {"role": "assistant", "content": [{"type": "text", "text": response_text}]}
        )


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
