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
- **hatch** for building the package

## Commands

### Development Commands

Commands for development:

- **Run tests**: `uv run pytest`
- **Run linter**: `uv run ruff check` (configured in pyproject.toml)
- **Format code**: `uv run ruff format` (configured in pyproject.toml)
- **Install dependencies**: `uv sync`
- **Install dev dependencies**: `uv sync --dev`
- **Build package**: `uv build`

### Application Commands

- **Summarize from URL**: `aira summarize -u <url>`
- **Summarize local file**: `aira summarize -f <file_path>`
- **Specify output directory**: `aira summarize -u <url> -o <output_dir>`

## Testing

The project uses pytest for testing with test files following the `*_test.py` pattern. Tests cover:

- Text parsing functions
- Completion tag extraction
- Edge cases for malformed input
