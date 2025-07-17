# AIRA

AI Research Assistant

## Installation

```bash
uv sync

# For development
uv sync --dev
```

### Install as system wide CLI tool

```bash
# Build the package
uv run build
# Install the package as uv tool
# Replace <version> with the version of the package that was build in the dist dir
uv tool install dist/aira-<version>-py3-none-any.whl
```

You should now be able to run `aira` from the command line.

```bash
aira --help
```

## Usage

```bash
aira summarize -u https://arxiv.org/abs/2106.05904
```

## Skills

### Summarize

A simple command-line program for that helps summarize and organize research papers

#### Main feature

- Input a research paper URL and output a formatted summary

#### Quality of Life Features

- Supports multiple-system prompts that you can select when you run the program
  - E.g. for when reading papers in different areas, for different research questions, or for different types of summaries (e.g. long vs short)
- Supports adding tags
  - Have the LLM add tags automatically based on a library of tags and descriptions, and even suggest additional tags
- Supports saving to a specific directory with a specific naming convention
  - E.g. to your local obsidian directory
