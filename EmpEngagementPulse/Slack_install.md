# Install.md — Employee Engagement Pulse

This guide sets up local dev + Replit demo using **uv**, **Slack Bolt (Socket Mode)**, **MongoDB Atlas**, **OpenAI**, and **Streamlit**.

> **Directory**: You specified `Voice2Slides`. We’ll place the app there (you can rename later).

```
Voice2Slides/
  .env                      # secrets (see below)
  pyproject.toml            # uv-managed dependencies
  src/pulse/
    __init__.py
    settings.py
    collector.py            # Slack ingest (Socket Mode)
    aggregator.py           # daily/weekly rollups
    dashboard.py            # Streamlit UI
  scripts/
    seed_slack.py           # optional synthetic/demo data poster
  Procfile                  # optional (local foreman/honcho)
  README.md
```

---

## 1) Prereqs

- Python **3.12**
- **uv** (pipx install uv) — or `pip install uv` if using pipx not available
- MongoDB Atlas account + project/cluster
- OpenAI API key
- Slack workspace where you can install a custom app

---

## 2) Slack App Setup (Socket Mode)

1. Create a new Slack App → *From scratch*.
2. **Basic Information** → App-Level Tokens → Generate a token with scope `connections:write` (this is your **SLACK\_APP\_TOKEN**, starts with `xapp-`).
3. **OAuth & Permissions** → Bot Token Scopes (minimum for public channels):
   - `channels:history`, `channels:read`, `reactions:read`, `users:read`, `chat:write`
   - If reading private channels: add `groups:history`, `groups:read`
4. Install the app to the workspace → copy **SLACK\_BOT\_TOKEN** (`xoxb-...`).
5. **Socket Mode** → Enable.
6. **Event Subscriptions** → (Socket Mode handles transport; still choose events):
   - Subscribe to bot events:
     - `message.channels`
     - `message.groups` (if using private channels)
     - `reaction_added`, `reaction_removed`
   - Save changes.
7. Determine Channel IDs to monitor:
   - Use **conversations.list** via `slack-cli` or API tester, or click channel → *About* → View channel ID.
   - Add them as a comma-separated list to `.env` `ALLOWED_CHANNELS`.

> **Note:** Threads are just messages with `thread_ts` — no extra event needed. Edits come as subtype `message_changed` (we ignore body text there for simplicity and re-pull reactions on change).

---

## 3) MongoDB Atlas Setup

1. Create a new **Project** and **Shared Cluster** (M0/M2 is fine for demo).
2. Add a database user and IP allow-list your dev IP (or `0.0.0.0/0` for quick demo).
3. Connection string: `MONGODB_URI` (copy SRV URI).
4. Create database `pulse` with collections: `messages`, `daily_agg`, `weekly_agg`, `channel_config`, `emoji_lexicon`.
5. **Vector Search Index** for `messages` on field `embedding`:

```json
{
  "fields": [
    {
      "type": "vector",
      "path": "embedding",
      "numDimensions": 1536,
      "similarity": "cosine"
    }
  ]
}
```

> Adjust `numDimensions` if your embedding model differs.

---

## 4) OpenAI Setup

- Create/obtain **OPENAI\_API\_KEY**. We’ll use:
  - Chat: `gpt-4o-mini` (JSON responses for sentiment)
  - Embeddings: `text-embedding-3-small`

---

## 5) Create `.env`

Create at project root:

```dotenv
# Slack
SLACK_BOT_TOKEN=xoxb-...
SLACK_APP_TOKEN=xapp-...
SLACK_SIGNING_SECRET=optional
ALLOWED_CHANNELS=C01234567,C08976543

# Mongo
MONGODB_URI=mongodb+srv://user:pass@cluster-url/pulse?retryWrites=true&w=majority
MONGO_DB=pulse

# OpenAI
OPENAI_API_KEY=sk-...

# App
PYTHONUNBUFFERED=1
```

> Keep this file out of version control.

---

## 6) `pyproject.toml` (uv)

Create at project root:

```toml
[project]
name = "engagement-pulse"
version = "0.1.0"
description = "Slack-based sentiment & insights dashboard"
requires-python = ">=3.12"

[project.dependencies]
slack-bolt = "^1.18.0"
slack-sdk = "^3.27.0"
pymongo = "^4.8.0"
pydantic = "^2.7.0"
openai = "^1.40.0"
python-dotenv = "^1.0.1"
pandas = "^2.2.2"
scikit-learn = "^1.5.1"
umap-learn = "^0.5.6"
streamlit = "^1.37.0"
ruff = "^0.5.0"
black = "^24.4.2"
pytest = "^8.3.1"
apscheduler = "^3.10.4"

[tool.uv]
index-url = "https://pypi.org/simple"

[tool.ruff]
line-length = 100

[tool.black]
line-length = 100
```

> Versions are examples; uv will lock exact versions.

---

## 7) Minimal Source Files

### `src/pulse/settings.py`

```python
from pydantic import BaseSettings

class Settings(BaseSettings):
    SLACK_BOT_TOKEN: str
    SLACK_APP_TOKEN: str
    SLACK_SIGNING_SECRET: str | None = None
    MONGODB_URI: str
    MONGO_DB: str = "pulse"
    OPENAI_API_KEY: str
    ALLOWED_CHANNELS: str | None = None

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
```

### `src/pulse/collector.py`

(identical to the version in **INITIAL.md**, you can copy/paste)

### `src/pulse/aggregator.py`

(identical to the version in **INITIAL.md**, you can copy/paste; later add APScheduler to run daily/weekly)

### `src/pulse/dashboard.py`

(identical to the version in **INITIAL.md**; expand with filters & more charts)

---

## 8) Optional: `scripts/seed_slack.py`

Posts a few synthetic messages (from the bot) into a target channel for testing.

```python
import os, random, time
from slack_sdk import WebClient

BOT = os.environ["SLACK_BOT_TOKEN"]
CH = os.environ.get("SEED_CHANNEL", "C01234567")
client = WebClient(token=BOT)

POSITIVES = [
  "Great job on hitting the sprint goal!",
  "Shipped the billing fix today 🎉",
  "Awesome pairing session; learned a lot."
]
NEGATIVES = [
  "Build keeps failing; feeling stuck…",
  "Late pages again last night 😞",
  "Blocked by flaky tests; deadline is tight."
]

for i in range(8):
    msg = random.choice(POSITIVES + NEGATIVES)
    r = client.chat_postMessage(channel=CH, text=msg)
    if random.random() < 0.5:
        client.reactions_add(channel=CH, timestamp=r["ts"], name="+1")
    time.sleep(1)
```

Run with: `SEED_CHANNEL=C01234567 uv run python scripts/seed_slack.py`

---

## 9) Procfile (optional)

For local `honcho`/`foreman`:

```
collector: uv run python -m src.pulse.collector
aggregator: uv run python -m src.pulse.aggregator
ui:        uv run streamlit run src/pulse/dashboard.py --server.port=8501 --server.headless=true
```

---

## 10) Install & Run

```bash
# from Voice2Slides/
uv venv
uv sync

# set env
export $(grep -v '^#' .env | xargs)

# 1) start collector (Socket Mode)
uv run python src/pulse/collector.py

# 2) in another terminal: run aggregator once (or set up APScheduler)
uv run python src/pulse/aggregator.py

# 3) dashboard
uv run streamlit run src/pulse/dashboard.py
```

Open [http://localhost:8501](http://localhost:8501) to view the dashboard.

---

## 11) Replit Notes

- Add **Secrets**: same keys as `.env`.
- Use Socket Mode (no public URL required).
- Set the Replit Run command to start both collector and Streamlit (e.g., use `tmux` or a simple shell script).
- Ensure the project stays awake if needed; Replit policies may require a paid plan or ping.

---

## 12) What You Need To Gather (Slack Connection)

- Workspace where you have permission to install a custom app.
- **SLACK\_APP\_TOKEN** (`xapp-...`, with `connections:write`).
- **SLACK\_BOT\_TOKEN** (`xoxb-...`, with scopes listed above).
- Channel IDs for monitoring (public/private as needed).
- (Optional) Signing secret if you later switch to Events API over HTTPS.

---

## 13) Next Steps Checklist

-

> From here, iterate on insights rules, privacy redaction, and more advanced topic clustering.

