# Emailcollie — Setup Guide

This document covers everything needed to get the project running from scratch. Applies equally to human developers and AI agents picking up this codebase.

## Stack

- **Backend**: FastAPI + ChromaDB (embedded) + sentence-transformers
- **Frontend**: React (Vite) — built statically and served by the backend
- **LLM**: Ollama running natively on macOS (Apple Silicon GPU)
- **Public access**: Cloudflare Tunnel → `emailcollie.nitinnataraj.com`

## Prerequisites

| Requirement | Notes |
|---|---|
| Python 3.11 | PyTorch has no wheels for 3.12+. Install via `brew install python@3.11` |
| Poetry | `curl -sSL https://install.python-poetry.org \| python3 -`; binary at `~/.local/bin/poetry` |
| Node.js + npm | For building the frontend |
| Ollama (native) | `brew install ollama` — do NOT use Docker (CPU only, no Apple Silicon GPU) |
| cloudflared | `brew install cloudflared` — for the public tunnel |

## 1. Clone and install

```bash
git clone git@github.com:nitinnat/emailcollie.git
cd emailcollie

# Use Python 3.11 and in-project venv
poetry config virtualenvs.in-project true
poetry env use /opt/homebrew/bin/python3.11
poetry install
```

## 2. Environment variables

Create `.env` at the project root (gitignored):

```bash
DASHBOARD_LLM_PROVIDER=ollama
DASHBOARD_LLM_MODEL=qwen3.5:35b-a3b
DASHBOARD_LLM_BASE_URL=http://localhost:11434
DASHBOARD_GOOGLE_REDIRECT_URI=https://emailcollie.nitinnataraj.com/api/auth/callback
```

To use Claude instead of Ollama:

```bash
DASHBOARD_LLM_PROVIDER=anthropic
DASHBOARD_LLM_MODEL=claude-haiku-4-5-20251001
DASHBOARD_LLM_API_KEY=<your-anthropic-api-key>
```

## 3. Google OAuth credentials

The app uses Gmail API for email access and Google OAuth for dashboard login.

1. Go to [Google Cloud Console](https://console.cloud.google.com/) → APIs & Services → Credentials
2. Create credentials → **Web application** (not Desktop app)
3. Add authorized redirect URI: `https://emailcollie.nitinnataraj.com/api/auth/callback`
4. Download as `credentials.json` and place it at the project root (gitignored)

First-time auth (generates `token.json`):

```bash
poetry run python examples/01_setup.py
```

Both `credentials.json` and `token.json` must exist at the project root before starting the backend.

## 4. LLM setup (Ollama)

Ollama must run natively — Docker blocks Apple Silicon GPU access.

```bash
# Install and start as a background service (auto-starts at login)
brew install ollama
brew services start ollama

# Pull the model (~23 GB)
ollama pull qwen3.5:35b-a3b
```

The brew service plist at `~/Library/LaunchAgents/homebrew.mxcl.ollama.plist` should include these env vars for performance:

```xml
<key>EnvironmentVariables</key>
<dict>
    <key>OLLAMA_FLASH_ATTENTION</key><string>1</string>
    <key>OLLAMA_KV_CACHE_TYPE</key><string>q8_0</string>
</dict>
```

**Important**: Qwen3.5 runs in thinking mode by default, adding significant latency. The app disables it by calling `/api/chat` with `think: false`. Do not switch back to `/api/generate` — it silently ignores `think: false`.

Verify Ollama is up: `curl http://localhost:11434/api/tags`

## 5. Build the frontend

The backend serves the frontend from `frontend/dist`. Build it once (and again after any UI changes):

```bash
cd frontend && npm install && npm run build
```

## 6. Start the stack

```bash
# From project root — starts backend + tunnel
./start.sh
```

Or manually:

```bash
# Backend
nohup .venv/bin/uvicorn api.main:app --port 8000 --host 127.0.0.1 --proxy-headers --forwarded-allow-ips=127.0.0.1 > /tmp/emailcollie-backend.log 2>&1 &

# Cloudflare tunnel
nohup cloudflared tunnel run emailcollie > /tmp/emailcollie-tunnel.log 2>&1 &
```

Use `nohup ... &` for both — plain `&` ties the process to the shell and it dies on terminal close.

## 7. Verify

- Local: `curl http://localhost:8000/api/sync/status`
- Public: https://emailcollie.nitinnataraj.com

## Syncing emails

Via the UI (requires login), or from terminal:

```bash
.venv/bin/python -c "
from gmail_parser.ingestion import IngestionPipeline
p = IngestionPipeline()
p.sync_labels()
p.full_sync(days_ago=30)
"
```

## Gotchas

- **Frontend 404**: `frontend/dist` doesn't exist — run `npm run build` first
- **OAuth error**: Must use **Web application** credentials, not Desktop app
- **Ollama in Docker**: CPU only on Apple Silicon — always run natively via `brew services`
- **Slow LLM**: Qwen3.5 thinking mode — the code disables it via `think: false` on `/api/chat`; don't revert to `/api/generate`
- **cloudflared dying**: Never use `brew services start cloudflared` — its plist has no tunnel args and silently exits; use `nohup` or `./start.sh`
- **Token expired**: Re-run `poetry run python examples/01_setup.py` to refresh `token.json`
