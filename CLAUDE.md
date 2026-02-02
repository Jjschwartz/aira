# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AIRA (AI Research Assistant) is a CLI tool for summarizing academic papers and research articles. The application downloads papers from URLs or processes local files, extracts metadata, and generates summaries optimized for research workflows.

## Architecture

The codebase is structured as a Python package with a simple CLI interface, with all code in the `aira` directory.

## Project Stack

The project uses:

- **Python version**: >=3.13
- **uv** for package management and dependency management
- **pytest** for testing
- **ruff** for linting and formatting
- **ty** for type checking
- **hatch** for building the package

## Commands

### Development Commands

Commands for development:

- **Run tests**: `uv run pytest`
- **Run linter**: `uv run ruff check` (configured in pyproject.toml)
- **Run type checker**: `uv run ty check`
- **Format code**: `uv run ruff format` (configured in pyproject.toml)
- **Install dependencies**: `uv sync`
- **Install dev dependencies**: `uv sync --dev`
- **Build package**: `uv build`

### Application Commands

- **Get help**: `aira --help`
- **Ingest**: `aira ingest <source>` - ingests a source and creates a new note in the read-later folder
- **Chat**: `aira chat <source>` - starts interactive chat mode, think claude code but for papers and documents

## Testing

The project uses pytest for testing with test files following the `*_test.py` pattern.

## Instructions

When working on a new feature, please follow the following process:

Don't write any code until I've approved the implementation or design strategy. For each request, propose 2-3 alternative strategies, architectures, or designs, clearly outlining tradeoffs for each. Recommend the best approach and actively ask clarifying questions to resolve ambiguities. I'd prefer extra discussion over incorrect assumptions.
