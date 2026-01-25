# AIRA V2 Design Document

## Overview

AIRA V2 transforms the CLI tool into a server-based system for capturing, processing, and organizing academic papers from any device. The system uses Obsidian Sync as the synchronization layer, with the server running on an existing GCP Ubuntu VM.

## Goals

1. **Low-friction paper capture** - One-click from browser, share sheet from mobile
2. **Multi-device note-taking** - Add notes from phone, laptop, anywhere
3. **Automatic sync** - All devices stay in sync via Obsidian Sync
4. **AI-powered processing** - Summaries, tags, and metadata extraction

## Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                    GCP Ubuntu VM (jonathon-workspace)            │
│                                                                  │
│  ┌─────────────────┐    ┌─────────────┐    ┌─────────────────┐  │
│  │    FastAPI      │───►│   Vault     │◄──►│    Obsidian     │  │
│  │    Server       │    │   Folder    │    │   (headless)    │  │
│  │                 │    │             │    │    + Sync       │  │
│  │  - /ingest      │    │  *.md files │    │                 │  │
│  │  - /papers      │    │             │    │                 │  │
│  │  - /notes       │    └─────────────┘    └─────────────────┘  │
│  │  - /queue       │           ▲                   │            │
│  └────────┬────────┘           │                   │            │
│           │                    │                   │            │
│           │              Server writes        Obsidian Sync     │
│           │              markdown here        handles sync      │
│           │                                        │            │
└───────────┼────────────────────────────────────────┼────────────┘
            │                                        │
       Port 8000                                     │
       (+ API key)                                   │
            │                           ┌────────────┴────────────┐
            │                           ▼            ▼            ▼
       ┌────┴─────────────────┐     Work         Phone        Home
       │                      │    Laptop      (Obsidian)    Laptop
       │  Chrome Extension    │   (Obsidian)                (Obsidian)
       │  iOS Shortcut        │
       │  Web UI              │
       │                      │
       └──────────────────────┘
```

## Components

### 1. FastAPI Server

**Location:** `aira/server/`

**Endpoints:**

```
POST /ingest
  Body: { url: string, notes?: string, tags?: string[] }
  Auth: X-API-Key header
  Response: { id: string, status: "queued" }

  Queues a paper for processing.

GET /queue
  Auth: X-API-Key header
  Response: { items: [{ id, url, status, title?, error? }] }

  Returns current processing queue with status.

GET /papers
  Auth: X-API-Key header
  Query: ?status=skimmed&tag=transformers
  Response: { papers: [{ id, title, author, year, tags, status }] }

  Lists papers with optional filtering.

GET /papers/{id}
  Auth: X-API-Key header
  Response: { paper details + notes }

  Returns full paper details.

POST /papers/{id}/notes
  Body: { content: string, source?: string }
  Auth: X-API-Key header
  Response: { note_id: string }

  Adds a note to an existing paper. Source indicates origin
  (phone, laptop, extension, etc.)

GET /health
  Response: { status: "ok", obsidian_running: bool }

  Health check endpoint.
```

**Authentication:**
- Simple API key in `X-API-Key` header
- Key stored in environment variable
- Reject requests without valid key

**Processing Queue:**
- SQLite database for persistence
- Background task processes queue
- States: `queued` → `processing` → `completed` | `failed`

### 2. Obsidian Headless Setup

**Purpose:** Run Obsidian with Sync on the server to handle file synchronization.

**Setup:**
```bash
# Install dependencies
sudo apt-get install -y xvfb libgtk-3-0 libnotify4 libnss3 libxss1 libasound2

# Download Obsidian AppImage
wget https://github.com/obsidianmd/obsidian-releases/releases/download/v1.5.3/Obsidian-1.5.3.AppImage
chmod +x Obsidian-1.5.3.AppImage

# Run with virtual display
Xvfb :99 -screen 0 1024x768x24 &
export DISPLAY=:99
./Obsidian-1.5.3.AppImage --no-sandbox
```

**Initial Configuration (one-time):**
1. Run with VNC temporarily to see the UI
2. Log into Obsidian account
3. Enable Sync, select vault
4. Configure vault settings
5. Disable VNC, run headlessly going forward

**Process Management:**
- Use systemd service for auto-restart
- Supervisor script to monitor health

### 3. Chrome Extension

**Location:** `extension/`

**Files:**
```
extension/
├── manifest.json      # Chrome extension manifest (v3)
├── popup.html         # Extension popup UI
├── popup.js           # Popup logic
├── popup.css          # Popup styles
├── background.js      # Service worker
├── options.html       # Settings page
└── options.js         # Settings logic
```

**Popup UI:**
```
┌─────────────────────────────────┐
│ AIRA                        [⚙] │
├─────────────────────────────────┤
│ URL: [current page URL    ]     │
│                                 │
│ Notes:                          │
│ ┌─────────────────────────────┐ │
│ │                             │ │
│ │                             │ │
│ └─────────────────────────────┘ │
│                                 │
│ Tags: [autocomplete input     ] │
│                                 │
│         [Add Paper]             │
├─────────────────────────────────┤
│ Recent:                         │
│ ○ Processing: "Attention Is..." │
│ ✓ Done: "BERT: Pre-training..." │
│ ✗ Failed: "Some Paper..."       │
│                                 │
│ [View All →]                    │
└─────────────────────────────────┘
```

**Features:**
- Auto-fills current tab URL
- Optional notes field
- Tag autocomplete from valid tags list
- Shows recent queue items with status
- Settings page for API URL and key

### 4. iOS Shortcut

**Setup:**
- Create shortcut that accepts URLs from share sheet
- Prompts for optional notes
- POSTs to `/ingest` endpoint
- Shows confirmation notification

**Shortcut Flow:**
```
1. Receive URL from share sheet
2. Show input dialog: "Add notes (optional)"
3. POST to https://[server]:8000/ingest
   Headers: X-API-Key: [stored key]
   Body: { url: [shared url], notes: [input], source: "ios-shortcut" }
4. Show notification: "Paper queued" or "Error: ..."
```

### 5. Web UI (Simple Dashboard)

**Location:** `aira/server/static/` or separate SPA

**Features (MVP):**
- View processing queue
- List papers with filtering
- Add paper manually (form)
- View paper details
- Add notes to paper

**Can be very simple initially** - even just server-rendered HTML templates.

## Data Model

### SQLite Schema

```sql
-- Processing queue
CREATE TABLE queue (
    id TEXT PRIMARY KEY,
    url TEXT NOT NULL,
    initial_notes TEXT,
    initial_tags TEXT,  -- JSON array
    source TEXT,        -- 'extension', 'shortcut', 'web', 'cli'
    status TEXT NOT NULL DEFAULT 'queued',
    error TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    processed_at TIMESTAMP
);

-- Papers (metadata cache, vault is source of truth)
CREATE TABLE papers (
    id TEXT PRIMARY KEY,
    url TEXT NOT NULL UNIQUE,
    title TEXT,
    author TEXT,
    year INTEGER,
    tags TEXT,          -- JSON array
    status TEXT,        -- 'skimmed', 'read'
    vault_path TEXT,    -- path to markdown file in vault
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP
);

-- Notes (for quick access, also stored in markdown)
CREATE TABLE notes (
    id TEXT PRIMARY KEY,
    paper_id TEXT NOT NULL REFERENCES papers(id),
    content TEXT NOT NULL,
    source TEXT,        -- 'phone', 'laptop', 'extension', etc.
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**Note:** The Obsidian vault (markdown files) is the source of truth. SQLite is a cache for fast querying and queue management.

### Markdown File Format

```markdown
---
title: "Attention Is All You Need"
author: "Vaswani et al"
year: 2017
source: "https://arxiv.org/abs/1706.03762"
tags:
  - stage/skimmed
  - transformers
  - attention
  - architecture
date_added: 2024-01-15
aira_id: "abc123"
---

## Summary
<!-- AIRA:SUMMARY:START -->
[AI-generated summary from ingestion]

**Problem:** ...
**Approach:** ...
**Key findings:** ...
**Connections:** ...
<!-- AIRA:SUMMARY:END -->

## Notes
<!-- AIRA:NOTES:START -->
### 2024-01-15 via extension
Initial thoughts when adding...

### 2024-01-16 via phone
While reading on the train, noticed that...

### 2024-01-17 via laptop
Deep dive notes: The key insight is...
<!-- AIRA:NOTES:END -->

## My Thoughts
[User-editable section - server never touches this]

Your free-form notes, connections, ideas...

[[Related Paper]] explores similar ideas...
```

**Section Ownership:**
| Section | Owner | Server Behavior |
|---------|-------|-----------------|
| Frontmatter | Shared | Server updates; preserves user additions |
| AIRA:SUMMARY | Server | Regenerated on re-process |
| AIRA:NOTES | Server | Append-only |
| My Thoughts | User | Never touched |

## File Structure

```
aira/
├── __main__.py              # CLI entry point (keep existing)
├── ingest.py                # Core ingestion logic (reuse)
├── config.py                # Configuration
├── types.py                 # Data models
├── llm.py                   # LLM utilities (reuse)
├── parse_source.py          # Source parsing (reuse)
├── export.py                # Markdown formatting (update)
│
├── server/                  # NEW: Server components
│   ├── __init__.py
│   ├── app.py               # FastAPI application
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── ingest.py        # POST /ingest
│   │   ├── papers.py        # GET/POST /papers
│   │   ├── queue.py         # GET /queue
│   │   └── health.py        # GET /health
│   ├── auth.py              # API key authentication
│   ├── queue.py             # Background processing queue
│   ├── database.py          # SQLite operations
│   ├── vault.py             # Vault file operations
│   └── config.py            # Server configuration
│
├── cli/                     # CLI commands (refactor from __main__)
│   ├── __init__.py
│   ├── ingest.py            # aira ingest
│   ├── chat.py              # aira chat
│   └── server.py            # aira server start/stop
│
└── tests/
    ├── server/
    │   ├── test_routes.py
    │   ├── test_queue.py
    │   └── test_vault.py
    └── ...

extension/                   # Chrome extension
├── manifest.json
├── popup.html
├── popup.js
├── popup.css
├── background.js
├── options.html
└── options.js

scripts/                     # Deployment scripts
├── setup-obsidian.sh        # Install Obsidian headlessly
├── aira-server.service      # systemd service file
└── deploy.sh                # Deployment script
```

## Configuration

### Server Config (`aira/server/config.py`)

```python
from pydantic_settings import BaseSettings

class ServerConfig(BaseSettings):
    # API
    api_key: str
    host: str = "0.0.0.0"
    port: int = 8000

    # Vault
    vault_path: str  # e.g., "/home/jonathon/obsidian-vault/papers"

    # Database
    database_path: str = "aira.db"

    # LLM (inherit from existing config)
    anthropic_api_key: str
    model: str = "claude-opus-4-20250514"
    max_tokens: int = 8000

    class Config:
        env_prefix = "AIRA_"
        env_file = ".env"
```

### Environment Variables

```bash
# .env on server
AIRA_API_KEY=your-secret-api-key
AIRA_VAULT_PATH=/home/jonathon/obsidian-vault/papers
AIRA_ANTHROPIC_API_KEY=sk-ant-...
```

## Deployment

### GCP VM Setup

```bash
# 1. SSH to VM
ssh jonathon-workspace.us-central1-a.reflectionai

# 2. Install system dependencies
sudo apt-get update
sudo apt-get install -y python3.11 python3.11-venv xvfb \
    libgtk-3-0 libnotify4 libnss3 libxss1 libasound2

# 3. Clone repo and setup
git clone git@github.com-jjschwartz:Jjschwartz/aira.git
cd aira
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[server]"

# 4. Setup Obsidian (see scripts/setup-obsidian.sh)
./scripts/setup-obsidian.sh

# 5. Configure environment
cp .env.example .env
# Edit .env with your values

# 6. Setup systemd services
sudo cp scripts/aira-server.service /etc/systemd/system/
sudo cp scripts/obsidian.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable aira-server obsidian
sudo systemctl start aira-server obsidian

# 7. Open firewall
gcloud compute firewall-rules create allow-aira \
    --allow tcp:8000 \
    --source-ranges 0.0.0.0/0 \
    --description "Allow AIRA API access"
```

### Chrome Extension Installation

1. Go to `chrome://extensions/`
2. Enable "Developer mode"
3. Click "Load unpacked"
4. Select the `extension/` folder
5. Click extension icon → Settings
6. Enter API URL: `http://34.10.53.186:8000`
7. Enter API Key: `your-secret-api-key`

### iOS Shortcut Setup

1. Open Shortcuts app
2. Create new shortcut
3. Add actions:
   - Receive URLs from Share Sheet
   - Ask for Input (optional notes)
   - Get Contents of URL (POST to API)
   - Show Notification (result)
4. Add to Share Sheet

## Security Considerations

1. **API Key** - All endpoints require valid API key
2. **HTTPS** - Consider adding Cloudflare for TLS (free)
3. **Rate Limiting** - Add basic rate limiting to prevent abuse
4. **Input Validation** - Validate URLs, sanitize inputs
5. **Firewall** - Consider restricting source IPs if possible

## Migration Path

### Phase 1: Server MVP
- [ ] FastAPI server with /ingest, /queue, /health
- [ ] SQLite queue management
- [ ] Background processing using existing ingest logic
- [ ] Basic API key auth
- [ ] Deploy to GCP VM

### Phase 2: Obsidian Integration
- [ ] Setup Obsidian headlessly on VM
- [ ] Configure Sync
- [ ] Vault file operations (write markdown)
- [ ] Section-aware updates

### Phase 3: Clients
- [ ] Chrome extension (popup + queue view)
- [ ] iOS Shortcut
- [ ] Simple web dashboard

### Phase 4: Notes & Polish
- [ ] POST /papers/{id}/notes endpoint
- [ ] Notes section in markdown
- [ ] Extension: add notes to existing papers
- [ ] Error handling and retry logic

## Open Questions

1. **HTTPS** - Use Cloudflare for free TLS, or self-signed cert, or plain HTTP behind VPN?

2. **Obsidian Sync conflicts** - If server and local device edit simultaneously, Obsidian Sync handles it, but worth testing edge cases.

3. **Vault structure** - Flat folder or organized by year/tag?

4. **Duplicate detection** - Check by URL, or also by title similarity?

5. **Re-processing** - Should there be a way to re-run AI summary on a paper?
