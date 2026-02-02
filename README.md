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

Now that you have installed the package, you can use the following commands to get started.

> **Note**: The following commands can also be run from the `aira` directory with `uv run aira <command>`.

### Get help

```bash
aira --help
```

### Ingest a paper

Ingest a paper from a source (url, file, etc) and create a new note in the read-later folder.

```bash
aira ingest https://arxiv.org/abs/2106.05904
```

### Chat with a paper

Start interactive chat mode, think claude code but for papers and documents.

```bash
aira chat https://arxiv.org/abs/2106.05904
```

## Server

The AIRA server provides a REST API for paper ingestion, used by the Chrome extension and other clients.

### Running the Server

```bash
uv run aira server
```

Or for development with auto-reload:

```bash
uv run aira server --reload
```

The server runs on `http://localhost:8000` by default.

### Configuration

The server can be configured via environment variables or a `.env` file:

| Variable | Description | Default |
|----------|-------------|---------|
| `API_KEY` | API key for authentication | `dev-api-key` |
| `HOST` | Server host | `0.0.0.0` |
| `PORT` | Server port | `8000` |
| `VAULT_PATH` | Directory for processed papers | `~/Documents/main/papers/toread` |
| `DATABASE_PATH` | SQLite database location | `~/.aira/aira.db` |
| `MODEL_NAME` | LLM model to use | `claude-opus-4-5-20251101` |

Example `.env` file:

```bash
API_KEY=your-secure-api-key
VAULT_PATH=/path/to/your/vault/papers
```

### API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check (no auth) |
| `/ingest` | POST | Queue a paper URL for processing |
| `/ingest/file` | POST | Upload and queue a local file |
| `/queue` | GET | List queue items |
| `/queue/{id}` | GET | Get specific queue item |

## Chrome Extension

The AIRA Chrome extension allows you to save papers directly from your browser. Requires the server to be running.

### Installation

1. Open `chrome://extensions` in Chrome
2. Enable "Developer mode" (toggle in top right)
3. Click "Load unpacked" and select the `extension` folder from this repository
4. Configure your API URL and key in the extension options

### Local File Support

To save local PDFs (opened with `file://` URLs) via the extension:

1. Go to `chrome://extensions`
2. Find the AIRA extension and click "Details"
3. Enable **"Allow access to file URLs"**

Without this permission, the extension cannot read local files to upload them to the server.

## Skills

- **Ingest** - take in source and creates a new note in the read-later folder, includes extracting metadata, generating an AI summary, generating tags, and adding the date-added date to the note
- **Chat** - takes in source and starts interactive chat mode, think claude code but for papers and documents
