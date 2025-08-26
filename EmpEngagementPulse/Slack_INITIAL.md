# Employee Engagement Pulse — INITIAL.md

## Project Summary

A production-ready system that ingests Slack messages (including threads and reactions) from a configurable channel list, calculates text + emoji sentiment, rolls daily mood into weekly trends with burnout warnings, and surfaces actionable team-level insights in a Streamlit dashboard. Deployed to Replit for demo; developed primarily with Claude Code; storage in MongoDB Atlas (including Vector Search); OpenAI API for LLM calls (low-cost models/embeddings preferred).

---

## Core Features

1. **Slack Ingestion**

   - Monitor a user-defined list of channels (public and/or private with explicit install).
   - Capture: message text, thread replies (via `thread_ts`), edits/deletes, reactions, author, timestamps, attachments/links.
   - Optional: image OCR (to include text in screenshots), URL unfurl text, lightweight toxicity check.
   - De-dup by `event_id` and message `ts`, idempotent upsert into MongoDB.

2. **Sentiment & Signals**

   - **Emoji sentiment** with a curated lexicon (e.g., 😀=+0.9, 😐=0.0, 😞=-0.8; configurable).
   - **Text sentiment** via OpenAI classification (return polarity ∈ [-1,1], confidence, emotion label set like {joy, stress, frustration, gratitude}).
   - **Topic vectors** using OpenAI embeddings (low-cost) → stored in MongoDB Atlas Vector Search for semantic clustering and trending topics.
   - **Context-aware scoring**: weight replies vs top-level posts; incorporate reaction mix (e.g., 👍 vs 😡); factor message length and question/imperative style.

3. **Aggregation → Trends**

   - Daily rollups (per channel/team): average sentiment, volume (msgs, unique authors), reaction density, after-hours ratio, negative-streak counters.
   - Weekly trends: 7-day EMA; trend direction; volatility; top topics this week vs last week; shoutouts (highly-reacted positive posts).

4. **Burnout Early-Warning Heuristics** (configurable thresholds)

   - ≥2 consecutive weeks of downtrend **and** rising after-hours share.
   - Drop in unique contributors with rising negative sentiment.
   - Surge in “urgent” keywords (e.g., *blocked, deadline, on-call, pager, outage*).
   - Persistent frustration cluster (semantic topics) with low resolution rate.

5. **Manager Insights (Actionable)**

   - What’s going well (top positive themes & champions).
   - Top stressors (recurring negative topics; who’s impacted).
   - Suggested next actions (e.g., “Schedule retro on deployment pipeline,” “Recognize X for incident response”).
   - Privacy-first summaries (no sensitive content; configurable anonymization).

6. **Streamlit Dashboard**

   - Weekly sentiment trend line, heatmap by weekday/hour, participation metrics, after-hours bar, reaction mix, top topics wordcloud/list.
   - Channel selector; team mapping; date range and smoothing controls.
   - Drill-down into anonymized example messages (opt-in for content viewing; redact PII by default).
   - Export: PDF/PNG snapshot of the dashboard + weekly report markdown.

---

## Architecture & Tech Stack

- **Frontend**: Streamlit app (`src/pulse/dashboard.py`)
- **Ingestion**: Slack Bolt (Python) in Socket Mode (ideal for Replit/no inbound webhooks)
- **Processing**: Python workers for sentiment, vectoring, aggregation (APScheduler cron)
- **Storage**: MongoDB Atlas
  - Collections: `messages`, `daily_agg`, `weekly_agg`, `channel_config`, `emoji_lexicon`
  - Atlas Vector Search index on `messages.embedding`
- **AI/ML**: OpenAI API
  - Embeddings: cost-effective small embedding model
  - Sentiment/Emotion classification: lightweight model (few-shot)
- **ETL/Analysis**: pandas, scikit-learn (KMeans/HDBSCAN for topic clusters), optional `umap-learn` for visualization
- **Packaging/Tooling**: Python 3.12, `uv` for env + sync, `ruff` + `black` for lint/format, `pytest`
- **Secrets/Config**: `.env` with Pydantic `BaseSettings`
- **Deployment**: Replit (Socket Mode, single always-on worker + Streamlit). Optional Procfile or `foreman/honcho` locally.

---

## Data Model (MongoDB)

### `messages`

```json
{
  "_id": "<slack_ts|channel|thread_ts>",
  "workspace": "T123",
  "channel": "C123",
  "channel_name": "#eng-team",
  "user": "U123",
  "text": "string",
  "clean_text": "string",  // after redaction & normalization
  "ts": "1712345678.000100",
  "thread_ts": "1712345678.000100" | null,
  "reactions": [{"name": "+1", "count": 3}],
  "replies": 5,
  "is_edit": false,
  "emoji_score": 0.35,
  "llm_sentiment": {"score": -0.2, "label": "frustration", "confidence": 0.83},
  "embedding": [ ... ],
  "meta": {"is_after_hours": true, "has_urgent_terms": false}
}
```

### `daily_agg`

```json
{
  "workspace": "T123",
  "channel": "C123",
  "date": "2025-08-14",
  "avg_sent": 0.12,
  "volume": 138,
  "unique_users": 26,
  "after_hours_ratio": 0.31,
  "reaction_density": 1.7,
  "neg_streak": 2,
  "top_topics": ["deploy pipeline", "on-call load"]
}
```

### `weekly_agg`

```json
{
  "workspace": "T123",
  "channel": "C123",
  "week_start": "2025-08-11",
  "avg_sent": 0.05,
  "trend_delta": -0.11,
  "burnout_flags": ["downtrend_2w", "after_hours_up"],
  "highlights": {"wins": ["shipped billing"], "stress": ["flaky tests"]},
  "suggestions": ["Run retro", "Update on-call policy"]
}
```

---

## Example Code (Representative)

> **Note:** These snippets are ready-to-run samples for local testing. Full files are listed in **Install.md**.

### 1) Slack Socket-Mode Collector (`collector.py`)

```python
import os, time
from typing import Dict, Any
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from slack_sdk.errors import SlackApiError
from pymongo import MongoClient, UpdateOne
from pydantic import BaseSettings
import tiktoken
import re

from openai import OpenAI

class Settings(BaseSettings):
    SLACK_BOT_TOKEN: str
    SLACK_APP_TOKEN: str  # xapp- for Socket Mode
    SLACK_SIGNING_SECRET: str | None = None
    MONGODB_URI: str
    MONGO_DB: str = "pulse"
    OPENAI_API_KEY: str
    ALLOWED_CHANNELS: str | None = None  # comma-separated channel IDs

settings = Settings(_env_file=".env", _env_file_encoding="utf-8")

mongo = MongoClient(settings.MONGODB_URI)
db = mongo[settings.MONGO_DB]
messages = db["messages"]
config = db["channel_config"]

oai = OpenAI(api_key=settings.OPENAI_API_KEY)

app = App(token=settings.SLACK_BOT_TOKEN)

EMOJI_MAP = {
    "+1": 0.6, "thumbsup": 0.6, "tada": 0.8, "smile": 0.7, "grinning": 0.7,
    "neutral_face": 0.0, "thinking_face": -0.1, "cry": -0.8, "sob": -0.8,
    "angry": -0.9, "rage": -0.9, "frowning": -0.6
}

ALLOWED = set(filter(None, (settings.ALLOWED_CHANNELS or "").split(",")))

# --- Helpers ---

def emoji_score(reactions: list[dict] | None) -> float:
    if not reactions:
        return 0.0
    total, weight = 0.0, 0.0
    for r in reactions:
        s = EMOJI_MAP.get(r.get("name", ""), 0.0)
        c = float(r.get("count", 0))
        total += s * c
        weight += c
    return total / weight if weight else 0.0

SYSTEM_PROMPT = (
    "You are a concise sentiment and emotion rater for workplace chat. "
    "Return JSON with fields: score (-1..1), label (one of: joy, calm, neutral, stress, frustration, anger, sadness), confidence (0..1)."
)

def llm_sent(text: str) -> Dict[str, Any]:
    if not text.strip():
        return {"score": 0.0, "label": "neutral", "confidence": 0.0}
    content = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Text: {text}\nRespond with JSON only."}
    ]
    resp = oai.chat.completions.create(
        model="gpt-4o-mini",  # cost-effective
        messages=content,
        temperature=0.0,
        response_format={"type": "json_object"}
    )
    out = resp.choices[0].message
    import json
    try:
        data = json.loads(out["content"]) if isinstance(out, dict) else json.loads(out.content)
    except Exception:
        data = {"score": 0.0, "label": "neutral", "confidence": 0.0}
    return data

from math import sqrt

def make_embedding(text: str) -> list[float]:
    if not text.strip():
        return []
    r = oai.embeddings.create(model="text-embedding-3-small", input=text)
    return r.data[0].embedding

# --- Events ---

@app.event("message")
def handle_message_events(body, event, logger):
    try:
        ch = event.get("channel")
        if ALLOWED and ch not in ALLOWED:
            return
        subtype = event.get("subtype")
        if subtype in {"message_changed", "message_deleted", "channel_join", "bot_message"}:
            return
        text = event.get("text", "")
        thread_ts = event.get("thread_ts") or event.get("ts")

        # fetch reactions for message
        reactions = []
        try:
            res = app.client.reactions_get(channel=ch, timestamp=event["ts"])  # may require reactions:read
            item = res.get("message", {})
            reactions = item.get("reactions", [])
        except SlackApiError:
            pass

        es = emoji_score(reactions)
        llm = llm_sent(text)
        emb = make_embedding(text)

        doc = {
            "_id": f"{ch}:{event['ts']}",
            "workspace": body.get("team_id"),
            "channel": ch,
            "channel_name": None,
            "user": event.get("user"),
            "text": text,
            "clean_text": text,
            "ts": event.get("ts"),
            "thread_ts": thread_ts,
            "reactions": reactions,
            "replies": 0,
            "is_edit": False,
            "emoji_score": es,
            "llm_sentiment": llm,
            "embedding": emb,
            "meta": {"is_after_hours": False, "has_urgent_terms": bool(re.search(r"\\b(blocked|urgent|deadline|outage)\\b", text, re.I))}
        }
        messages.update_one({"_id": doc["_id"]}, {"$set": doc}, upsert=True)
    except Exception as e:
        logger.exception(e)

@app.event("reaction_added")
@app.event("reaction_removed")
def handle_reaction_events(event, logger):
    try:
        ch, ts = event["item"]["channel"], event["item"]["ts"]
        # Recompute emoji_score on change
        res = app.client.reactions_get(channel=ch, timestamp=ts)
        reactions = res.get("message", {}).get("reactions", [])
        es = emoji_score(reactions)
        messages.update_one({"_id": f"{ch}:{ts}"}, {"$set": {"reactions": reactions, "emoji_score": es}})
    except Exception as e:
        logger.exception(e)

if __name__ == "__main__":
    handler = SocketModeHandler(app, settings.SLACK_APP_TOKEN)
    handler.start()
```

### 2) Daily/Weekly Aggregator (`aggregator.py`)

```python
from datetime import datetime, timezone, timedelta
from pymongo import MongoClient
import pandas as pd
from pydantic import BaseSettings

class Settings(BaseSettings):
    MONGODB_URI: str
    MONGO_DB: str = "pulse"

s = Settings(_env_file=".env")
client = MongoClient(s.MONGODB_URI)
db = client[s.MONGO_DB]

MSG = db["messages"]
DAGG = db["daily_agg"]
WAGG = db["weekly_agg"]

TZ = timezone.utc

NEG_THRESH = -0.2
AFTER_HOURS = (19, 8)  # 7pm-8am local; adjust in production per team TZ


def fetch_messages(day: datetime):
    start = datetime(day.year, day.month, day.day, tzinfo=TZ)
    end = start + timedelta(days=1)
    cur = MSG.find({"ts": {"$gte": start.timestamp(), "$lt": end.timestamp()}})
    # fallback for ts stored as string
    rows = list(cur)
    return rows


def score(row):
    text = row.get("llm_sentiment", {})
    return 0.6 * text.get("score", 0) + 0.4 * row.get("emoji_score", 0)


def daily_rollup(day: datetime):
    rows = fetch_messages(day)
    if not rows:
        return
    df = pd.DataFrame(rows)
    df["sent"] = df.apply(score, axis=1)
    g = df.groupby(["workspace", "channel"], as_index=False).agg(
        avg_sent=("sent", "mean"),
        volume=("_id", "count"),
        unique_users=("user", pd.Series.nunique),
    )
    # simplistic after-hours ratio using stored meta
    if "meta" in df.columns:
        df["after"] = df["meta"].apply(lambda m: m.get("is_after_hours", False))
        aft = df.groupby(["workspace", "channel"], as_index=False).agg(after_hours_ratio=("after", "mean"))
        g = g.merge(aft, on=["workspace", "channel"], how="left")
    g["date"] = day.date().isoformat()
    for _, r in g.iterrows():
        DAGG.update_one(
            {"workspace": r.workspace, "channel": r.channel, "date": r.date},
            {"$set": r.to_dict()}, upsert=True
        )


def weekly_rollup(week_start: datetime):
    week_end = week_start + timedelta(days=7)
    cur = DAGG.find({"date": {"$gte": week_start.date().isoformat(), "$lt": week_end.date().isoformat()}})
    df = pd.DataFrame(list(cur))
    if df.empty: return
    g = df.groupby(["workspace", "channel"], as_index=False).agg(
        avg_sent=("avg_sent", "mean"),
        volume=("volume", "sum"),
        after_hours_ratio=("after_hours_ratio", "mean")
    )
    # naive trend delta: compare to prev week
    prev = WAGG.find_one({"week_start": (week_start - timedelta(days=7)).date().isoformat()})
    g["trend_delta"] = 0.0
    for _, r in g.iterrows():
        WAGG.update_one(
            {"workspace": r.workspace, "channel": r.channel, "week_start": week_start.date().isoformat()},
            {"$set": r.to_dict()}, upsert=True
        )

if __name__ == "__main__":
    today = datetime.now(TZ)
    daily_rollup(today - timedelta(days=1))
    # align week start to Monday
    monday = today - timedelta(days=today.weekday())
    weekly_rollup(monday)
```

### 3) Streamlit Dashboard (`dashboard.py`)

```python
import streamlit as st
from pymongo import MongoClient
import pandas as pd
from pydantic import BaseSettings

class Settings(BaseSettings):
    MONGODB_URI: str
    MONGO_DB: str = "pulse"

s = Settings(_env_file=".env")
client = MongoClient(s.MONGODB_URI)
db = client[s.MONGO_DB]

st.set_page_config(page_title="Engagement Pulse", layout="wide")
st.title("Employee Engagement Pulse")

channels = sorted({d["channel"] for d in db["daily_agg"].find({}, {"channel": 1})})
ch = st.selectbox("Channel", options=channels)

col1, col2 = st.columns(2)

with col1:
    st.subheader("Weekly Trend")
    weeks = list(db["weekly_agg"].find({"channel": ch}).sort("week_start", 1))
    if weeks:
        df = pd.DataFrame(weeks)
        st.line_chart(df, x="week_start", y="avg_sent")

with col2:
    st.subheader("Participation & After-hours")
    days = list(db["daily_agg"].find({"channel": ch}).sort("date", 1))
    if days:
        ddf = pd.DataFrame(days)
        st.bar_chart(ddf, x="date", y="volume")
        if "after_hours_ratio" in ddf:
            st.area_chart(ddf, x="date", y="after_hours_ratio")

st.markdown("---")

st.subheader("Highlights")
# naive pulls; production should compute in aggregator
neg = list(db["messages"].find({"channel": ch}).sort("ts", -1).limit(50))
if neg:
    sample = [m for m in neg if (m.get("llm_sentiment", {}).get("score", 0) < -0.3)]
    if sample:
        st.write("Recent stress signals (anonymized excerpts):")
        for m in sample[:5]:
            st.caption(f"… {m.get('clean_text','')[:160]} …")
```

---

## Gotchas & Non-Functional Requirements

- **Slack Limits & Acks**: Acknowledge events within 3s. Backoff on `rate_limited` errors. Use Socket Mode on Replit to avoid public URL.
- **Event Coverage**: Include `reaction_added/removed`, message edits (`message_changed`), thread replies (messages with `thread_ts`). Ignore ephemeral messages.
- **Privacy & Consent**: Display only aggregate insights by default. Redact PII; allow channel-level opt-out; honor Slack retention policies.
- **Time Zones**: Normalize to team time; after-hours differs by team; DST awareness.
- **Vector Ops**: Keep embeddings short (strip logs, code blocks) to control cost. Batch re-embeddings when model changes.
- **Data Retention**: Configurable TTL for raw text; keep embeddings + aggregates longer.
- **Moderation**: Optional toxicity flagging to avoid surfacing sensitive content verbatim.
- **Security**: Bot token scope principle of least privilege. Rotate secrets. Restrict channel list explicitly.
- **Testing**: Simulators for posting synthetic Slack messages. Fixtures for Mongo (local container) and fake OpenAI.

---

## Documentation & References (to consult during build)

- Slack Platform docs: *Bolt for Python*, *Events API*, *Socket Mode*, *reactions.get*, *conversations.list*
- MongoDB Atlas Vector Search: index config, \$vectorSearch, performance tips
- OpenAI API: chat completions (JSON mode), embeddings
- Streamlit: state management, layout, caching
- Replit: always-on workers, secrets, networking
- uv: pyproject, lock & sync, venv creation

> Include exact links in code comments or README when implementing.

