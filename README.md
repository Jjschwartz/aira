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

- **Import** - take in source and returns metadata
- **Summarize** - take in source and returns AI summary in chosen template (could be part of 2, or standalone)
- **Tag** - take in source and return set of tags, (could be part of 2, or standalone)
- **Chat** - takes in source and starts interactive chat mode, think claude code but for papers and documents
