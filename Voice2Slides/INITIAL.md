# Voice2Slides — INITIAL.md

## Overview

Generate a polished slide deck from a \~3‑minute spoken prompt. Users can upload or record audio; the app transcribes it, drafts a slide outline + speaker notes, renders an HTML slideshow (Reveal.js), and exports a PDF. Content is stored in MongoDB Atlas with embeddings to enable future retrieval/edits.

---

## Core Features (v1)

- **Audio input:** Upload (WAV/MP3/M4A/WEBM) and in‑browser recording (optional) capped at \~3 minutes.
- **Transcription:** OpenAI audio transcription (primary) with optional local fallback (faster‑whisper) if desired.
- **Deck synthesis:** LLM turns transcript into a structured JSON deck with ≥5 slides (title, bullets, speaker notes).
- **Rendering:** Generate **Reveal.js** HTML file with theme selection, slide numbers, and keyboard nav.
- **PDF export:** Headless Chromium (Playwright) prints the HTML deck to PDF.
- **Speaker notes:** Embedded via `<aside class="notes">` in Reveal; separate downloadable `SpeakerNotes.md`.
- **Persistence:** Store transcript, deck JSON, and per‑slide embeddings (OpenAI text embeddings) in **MongoDB Atlas**.
- **Project memory:** Vector search to re‑use prior decks/prompts (e.g., “make the same style as last time”).
- **Streamlit UI:** Single‑page app with tabs: *Record/Upload*, *Review Transcript*, *Generate Deck*, *Preview & Export*.
- **Production polish:** Structured outputs (Pydantic), logging, retries, rate‑limit backoff, error surfaces.

### Nice‑to‑have (v1.1+)

- **Branding/Theming:** Custom theme CSS (colors, fonts, logo).
- **Section slides:** Agenda & summary slides, auto‑generated.
- **Editing UI:** Inline edits to slide titles/bullets/notes before export; regenerate selected slides.
- **Images:** Optional stock/placeholder images (LLM captions → image search or placeholders).
- **Multi‑language:** Detect language in audio; output deck in the same language.

---

## Architecture & Data Flow

1. **Audio capture** → local temp file (normalize: 16kHz mono WAV via FFmpeg).
2. **Transcribe** → OpenAI audio transcription (primary) returns text + optional timestamps.
3. **Synthesize deck** → Chat completion with a strict JSON schema → ≥ 5 slides with notes.
4. **Render** → Jinja2 template to Reveal.js HTML (`/artifacts/deck.html`).
5. **Export PDF** → Playwright/Chromium prints `?print-pdf` version to `/artifacts/deck.pdf`.
6. **Persist** → MongoDB Atlas: one document per deck (meta, transcript, JSON slides); a child collection stores per‑slide embeddings for retrieval.

---

## Tech Stack

- **Frontend**: Streamlit (tabs, file uploader, progress, preview via `components.html`), optional `streamlit-webrtc` for recording.
- **Templating**: Jinja2 → Reveal.js (CDN) theme (default: "black"), slide numbers, hash nav.
- **Backend/Orchestration**: Python 3.12+, `uv` for environment + running.
- **AI**: OpenAI Python SDK:
  - **Transcription**: `gpt-4o-transcribe` (primary) or `whisper-1` (fallback)
  - **Deck Generation**: `gpt-4o-mini` (fast/low‑cost) or `o4-mini` (higher reasoning when needed)
  - **Embeddings**: `text-embedding-3-small` (1536‑dim)
- **Storage**: MongoDB Atlas (Vector Search with HNSW index on 1536‑dim embeddings).
- **Export**: Playwright (Chromium) for PDF; manual browser print fallback.
- **Utilities**: `ffmpeg` (system), `pydub` or `ffmpeg-python` for audio normalization; `pydantic` for schemas; `pymongo` for DB.
- **Deployment**: Local dev + Replit demo (Replit secrets for env vars; `replit.yaml`).

---

## Example Code (illustrative snippets)

> Folder layout (condensed):

```
Voice2Slides/
  app.py
  src/voice2slides/
    __init__.py
    llm.py
    render.py
    storage.py
    audio.py
    schemas.py
  templates/reveal.html.j2
  artifacts/                 # generated outputs (gitignored)
  pyproject.toml
  .env.example
```

### 1) Transcription

```python
# src/voice2slides/audio.py
from openai import OpenAI
from pydub import AudioSegment
from pathlib import Path
import io, tempfile

client = OpenAI()

SUPPORTED_EXTS = {".wav", ".mp3", ".m4a", ".webm"}

def normalize_audio_to_wav(file_bytes: bytes) -> io.BytesIO:
    # ensure 16kHz mono wav for consistent ASR
    audio = AudioSegment.from_file(io.BytesIO(file_bytes))
    audio = audio.set_channels(1).set_frame_rate(16000)
    out_buf = io.BytesIO()
    audio.export(out_buf, format="wav")
    out_buf.seek(0)
    return out_buf

def transcribe_audio(file_bytes: bytes, model: str = "gpt-4o-transcribe") -> str:
    wav_io = normalize_audio_to_wav(file_bytes)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp.write(wav_io.read())
        tmp.flush()
        audio_path = Path(tmp.name)
    with open(audio_path, "rb") as f:
        resp = client.audio.transcriptions.create(model=model, file=f)
    return resp.text.strip()
```

### 2) Deck planning (structured JSON)

```python
# src/voice2slides/schemas.py
from pydantic import BaseModel, Field
from typing import List

class Slide(BaseModel):
    title: str = Field(min_length=3)
    bullets: List[str] = Field(min_items=1)
    notes: str

class Deck(BaseModel):
    topic: str
    slides: List[Slide] = Field(min_items=5)
```

```python
# src/voice2slides/llm.py
from openai import OpenAI
from .schemas import Deck
import json

client = OpenAI()

SYSTEM = (
    "You turn transcripts into structured slide decks. Return ONLY JSON matching the Deck schema."
)

DECK_PROMPT = (
    "Create a conference-ready deck with at least 5 slides. Each slide: concise title, 3-6 bullets, speaker notes."
)

def plan_deck(transcript: str, model: str = "gpt-4o-mini") -> Deck:
    messages = [
        {"role": "system", "content": SYSTEM},
        {
            "role": "user",
            "content": f"Transcript:\n{transcript}\n\n{DECK_PROMPT}\nOutput JSON for fields: topic, slides[] (title, bullets[], notes).",
        },
    ]
    resp = client.chat.completions.create(model=model, messages=messages, response_format={"type": "json_object"})
    deck = Deck.model_validate_json(resp.choices[0].message.content)
    return deck
```

### 3) Rendering to Reveal.js HTML

```python
# src/voice2slides/render.py
from jinja2 import Environment, FileSystemLoader, select_autoescape
from pathlib import Path
from .schemas import Deck

TEMPLATES = Path(__file__).resolve().parents[2] / "templates"
ARTIFACTS = Path(__file__).resolve().parents[2] / "artifacts"
ARTIFACTS.mkdir(exist_ok=True)

env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=select_autoescape())

def render_deck_html(deck: Deck, theme: str = "black") -> Path:
    tpl = env.get_template("reveal.html.j2")
    html = tpl.render(deck=deck.model_dump(), theme=theme)
    out = ARTIFACTS / "deck.html"
    out.write_text(html, encoding="utf-8")
    return out
```

`` (excerpt)

```html
<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{{ deck.topic }} — Voice2Slides</title>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/reveal.js@5/dist/reveal.css" />
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/reveal.js@5/dist/theme/{{ theme }}.css" id="theme" />
  <style>
    .reveal section ul { line-height: 1.4; }
    .reveal .slides { font-size: 30px; }
  </style>
</head>
<body>
<div class="reveal">
  <div class="slides">
    {% for s in deck.slides %}
    <section>
      <h2>{{ s.title }}</h2>
      <ul>
        {% for b in s.bullets %}<li>{{ b }}</li>{% endfor %}
      </ul>
      <aside class="notes">{{ s.notes }}</aside>
    </section>
    {% endfor %}
  </div>
</div>
<script src="https://cdn.jsdelivr.net/npm/reveal.js@5/dist/reveal.js"></script>
<script>Reveal.initialize({hash: true, slideNumber: true});</script>
</body>
</html>
```

### 4) Export to PDF (Chromium)

```python
# src/voice2slides/render.py (continued)
from playwright.sync_api import sync_playwright

def export_pdf_from_html(html_path: Path) -> Path:
    pdf_path = html_path.with_suffix(".pdf")
    url = f"file://{html_path.resolve()}?print-pdf"
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(url, wait_until="networkidle")
        page.pdf(path=str(pdf_path), format="A4", landscape=True, print_background=True)
        browser.close()
    return pdf_path
```

### 5) Persist to MongoDB Atlas (with embeddings)

```python
# src/voice2slides/storage.py
from openai import OpenAI
from pymongo import MongoClient
from typing import List

client = OpenAI()

class Store:
    def __init__(self, mongo_uri: str, db: str = "voice2slides"):
        self.mc = MongoClient(mongo_uri)
        self.db = self.mc[db]
        self.decks = self.db["decks"]        # one doc per deck
        self.slides = self.db["slides_vec"]  # one doc per slide (with embedding)

    def upsert_deck(self, deck_json: dict, transcript: str, project: str) -> str:
        res = self.decks.insert_one({
            "project": project,
            "transcript": transcript,
            "deck": deck_json,
        })
        deck_id = str(res.inserted_id)
        # embed each slide
        for idx, s in enumerate(deck_json["slides"]):
            text = s["title"] + "\n" + "\n".join(s["bullets"]) + "\n" + s["notes"]
            emb = client.embeddings.create(model="text-embedding-3-small", input=text).data[0].embedding
            self.slides.insert_one({
                "deck_id": deck_id,
                "slide_index": idx,
                "text": text,
                "embedding": emb,
            })
        return deck_id
```

### 6) Streamlit App (top-level)

```python
# app.py
import streamlit as st
from dotenv import load_dotenv
from src.voice2slides.audio import transcribe_audio
from src.voice2slides.llm import plan_deck
from src.voice2slides.render import render_deck_html, export_pdf_from_html
from src.voice2slides.storage import Store
from pathlib import Path
import os

load_dotenv()
MONGO_URI = os.getenv("MONGODB_URI")
store = Store(MONGO_URI)

st.set_page_config(page_title="Voice2Slides", layout="wide")
st.title("🎙️ → 📑 Voice2Slides")

with st.sidebar:
    theme = st.selectbox("Theme", ["black", "white", "league", "moon", "night", "serif", "simple", "solarized"], index=0)
    project = st.text_input("Project name", value="default")

st.header("1) Upload or Record Audio")
audio_file = st.file_uploader("Upload audio (WAV/MP3/M4A/WEBM)", type=["wav","mp3","m4a","webm"])
# (Optional) Add streamlit-webrtc recorder later

if audio_file and st.button("Transcribe"):
    with st.spinner("Transcribing..."):
        transcript = transcribe_audio(audio_file.read())
    st.session_state["transcript"] = transcript
    st.success("Transcribed.")
    st.text_area("Transcript", transcript, height=200)

if st.session_state.get("transcript") and st.button("Generate Deck"):
    with st.spinner("Drafting slides..."):
        deck = plan_deck(st.session_state["transcript"]).model_dump()
    html_path = render_deck_html(deck, theme=theme)
    st.session_state["deck_html"] = str(html_path)
    st.session_state["deck_json"] = deck
    st.success("Deck generated.")

if st.session_state.get("deck_html"):
    st.header("2) Preview & Export")
    with open(st.session_state["deck_html"], "r", encoding="utf-8") as f:
        html_str = f.read()
    st.components.v1.html(html_str, height=600, scrolling=True)
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Export PDF"):
            pdf_path = export_pdf_from_html(Path(st.session_state["deck_html"]))
            with open(pdf_path, "rb") as f:
                st.download_button("Download PDF", data=f, file_name="deck.pdf", mime="application/pdf")
    with col2:
        if st.button("Save to MongoDB"):
            deck_id = store.upsert_deck(st.session_state["deck_json"], st.session_state["transcript"], project)
            st.success(f"Saved. Deck ID: {deck_id}")
```

---

## Phases & Acceptance

**Phase 1 — Core happy path**

- Upload audio → transcribe → generate ≥5‑slide deck → HTML preview → PDF export → save to Atlas.
- *Acceptance*: 3‑minute English input yields deck with notes; HTML+PDF downloadable; document saved.

**Phase 2 — UX polish**

- Theming, slide numbers, agenda/summary slides, improved error messaging, persistent projects.

**Phase 3 — Editing & Retrieval**

- Inline edits, per‑slide regenerate, similarity search over prior slides/transcripts.

**Phase 4 — Production hardening**

- Auth (Streamlit secrets), audit logs, usage metrics, retry/backoff, observability.

---

## Other Considerations (gotchas)

- **Vector dims/index**: Ensure Atlas index `numDimensions=1536` for `text-embedding-3-small`.
- **Replit headless browser**: Playwright must install Chromium on first run; cold start time.
- **File sizes**: Enforce size/time limits; WEBM/Opus needs FFmpeg.
- **Rate limits**: Implement exponential backoff; chunk long transcripts if ever extended.
- **Content safety**: Transcription may hallucinate rare segments; show transcript for user review/edits before generation.
- **Secrets**: Use `.env` locally; Replit Secrets in the dashboard (don’t commit).
- **PDF fidelity**: Use `?print-pdf` for Reveal; page breaks may need tuning.
- **i18n**: Use the same language for output as detected in transcript.

---

## Documentation Sources to reference during dev

- OpenAI **Models** & **Pricing**
- OpenAI **Audio Transcriptions** (Whisper / GPT‑4o Transcribe)
- OpenAI **Embeddings** (text‑embedding‑3‑small)
- OpenAI **Chat Completions** / **Responses** API
- MongoDB Atlas **Vector Search** & Python driver
- Reveal.js **PDF export** docs
- Playwright Python **page.pdf**
- Streamlit & `streamlit-webrtc`
- FFmpeg usage (audio resampling)

(Links in Install.md)

