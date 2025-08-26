# Voice2Slides — Install.md

This guide sets up local dev and a Replit demo using **uv**, **Streamlit**, **OpenAI API**, **MongoDB Atlas**, **Reveal.js**, and **Playwright (Chromium)** for PDF export.

> **Assumptions**
>
> - OS: Ubuntu (or WSL) locally; Replit for demo.
> - Python 3.12+
> - You have an **OpenAI API key** and a **MongoDB Atlas** account.
> - Directory: `Voice2Slides/` (project root)

---

## 0) Create project structure

```bash
mkdir -p Voice2Slides/{src/voice2slides,templates,artifacts,scripts}
cd Voice2Slides
```

---

## 1) Install uv

- **Linux/macOS**

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
# restart shell or: source ~/.profile
uv --version
```

- **Windows (PowerShell)**

```powershell
irm https://astral.sh/uv/install.ps1 | iex
uv --version
```

---

## 2) Python project files

Create ``

```toml
[project]
name = "voice2slides"
version = "0.1.0"
description = "Voice → slide deck generator (Streamlit + OpenAI + Reveal.js)"
requires-python = ">=3.12"
dependencies = [
  "python-dotenv>=1.0",
  "streamlit>=1.36",
  "openai>=1.30",
  "pymongo>=4.7",
  "pydantic>=2.7",
  "jinja2>=3.1",
  "pydub>=0.25",
  "ffmpeg-python>=0.2",
  "playwright>=1.44",
  "typing-extensions>=4.11",
  # optional (recording)
  "streamlit-webrtc>=0.47",
]

[tool.uv]
# make uv treat this as a project
editable = true
```

Create ``

```ini
# Copy to .env and fill values
OPENAI_API_KEY=sk-...
MONGODB_URI=mongodb+srv://user:pass@cluster/voice2slides?retryWrites=true&w=majority
ATLAS_DB=voice2slides
ATLAS_SLIDES_COLLECTION=slides_vec
ATLAS_DECKS_COLLECTION=decks
OPENAI_TRANSCRIBE_MODEL=gpt-4o-transcribe  # or whisper-1
OPENAI_CHAT_MODEL=gpt-4o-mini              # or o4-mini
OPENAI_EMBEDDINGS_MODEL=text-embedding-3-small
```

Create ``

```gitignore
.env
artifacts/
.playwright/
__pycache__/
```

Install deps (creates venv automatically):

```bash
uv sync
# Install browser for Playwright PDF
uv run playwright install chromium
```

Ensure **FFmpeg** is available (audio resampling):

```bash
sudo apt-get update && sudo apt-get install -y ffmpeg
ffmpeg -version
```

---

## 3) MongoDB Atlas setup

1. In Atlas, create a **new Project** (e.g., `Voice2Slides`) and a free/paid **Cluster**.
2. Create a **Database** `voice2slides` with collections: `decks`, `slides_vec`.
3. **Create a Vector Search index** on `slides_vec` for field `embedding`:

Create ``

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

> 1536 dims matches `text-embedding-3-small`.

You can also create this in the Atlas UI (Vector Search → Create Index) and paste the JSON.

---

## 4) App source files

Create ``

```python
__all__ = []
```

Create `` (same as in INITIAL.md)

```python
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

Create `` (transcription helper)

```python
from openai import OpenAI
from pydub import AudioSegment
import io, tempfile, os
from pathlib import Path

client = OpenAI()

def normalize_audio_to_wav(file_bytes: bytes) -> io.BytesIO:
    audio = AudioSegment.from_file(io.BytesIO(file_bytes))
    audio = audio.set_channels(1).set_frame_rate(16000)
    buf = io.BytesIO()
    audio.export(buf, format="wav")
    buf.seek(0)
    return buf

def transcribe_audio(file_bytes: bytes, model: str | None = None) -> str:
    model = model or os.getenv("OPENAI_TRANSCRIBE_MODEL", "gpt-4o-transcribe")
    wav_io = normalize_audio_to_wav(file_bytes)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp.write(wav_io.read()); tmp.flush()
        path = Path(tmp.name)
    with open(path, "rb") as f:
        resp = client.audio.transcriptions.create(model=model, file=f)
    return resp.text.strip()
```

Create `` (deck generator)

```python
from openai import OpenAI
from .schemas import Deck
import os

client = OpenAI()

SYSTEM = (
    "You turn transcripts into structured slide decks. Return ONLY JSON matching the Deck schema."
)

PROMPT = (
    "Create a conference-ready deck with at least 5 slides. Each slide: concise title, 3-6 bullets, speaker notes."
)

def plan_deck(transcript: str, model: str | None = None) -> Deck:
    model = model or os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": f"Transcript:\n{transcript}\n\n{PROMPT}\nOutput strict JSON with fields: topic, slides[] (title, bullets[], notes)."}
    ]
    resp = client.chat.completions.create(model=model, messages=messages, response_format={"type": "json_object"})
    return Deck.model_validate_json(resp.choices[0].message.content)
```

Create `` (HTML & PDF)

```python
from jinja2 import Environment, FileSystemLoader, select_autoescape
from pathlib import Path
from .schemas import Deck
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = ROOT / "templates"
ARTIFACTS = ROOT / "artifacts"
ARTIFACTS.mkdir(exist_ok=True)

env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=select_autoescape())

def render_deck_html(deck: Deck, theme: str = "black") -> Path:
    tpl = env.get_template("reveal.html.j2")
    html = tpl.render(deck=deck.model_dump(), theme=theme)
    out = ARTIFACTS / "deck.html"
    out.write_text(html, encoding="utf-8")
    return out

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

Create `` (MongoDB + embeddings)

```python
from openai import OpenAI
from pymongo import MongoClient
import os

client = OpenAI()

class Store:
    def __init__(self, mongo_uri: str | None = None, db: str | None = None):
        mongo_uri = mongo_uri or os.getenv("MONGODB_URI")
        db = db or os.getenv("ATLAS_DB", "voice2slides")
        self.mc = MongoClient(mongo_uri)
        self.db = self.mc[db]
        self.decks = self.db[os.getenv("ATLAS_DECKS_COLLECTION", "decks")]
        self.slides = self.db[os.getenv("ATLAS_SLIDES_COLLECTION", "slides_vec")]

    def upsert_deck(self, deck_json: dict, transcript: str, project: str) -> str:
        res = self.decks.insert_one({"project": project, "transcript": transcript, "deck": deck_json})
        deck_id = str(res.inserted_id)
        model = os.getenv("OPENAI_EMBEDDINGS_MODEL", "text-embedding-3-small")
        for idx, s in enumerate(deck_json["slides"]):
            text = s["title"] + "\n" + "\n".join(s["bullets"]) + "\n" + s["notes"]
            emb = client.embeddings.create(model=model, input=text).data[0].embedding
            self.slides.insert_one({
                "deck_id": deck_id,
                "slide_index": idx,
                "text": text,
                "embedding": emb,
            })
        return deck_id
```

Create ``

```html
<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{{ deck.topic }} — Voice2Slides</title>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/reveal.js@5/dist/reveal.css" />
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/reveal.js@5/dist/theme/{{ theme }}.css" id="theme" />
  <style>.reveal .slides { font-size: 30px; }</style>
</head>
<body>
<div class="reveal"><div class="slides">
  {% for s in deck.slides %}
  <section>
    <h2>{{ s.title }}</h2>
    <ul>{% for b in s.bullets %}<li>{{ b }}</li>{% endfor %}</ul>
    <aside class="notes">{{ s.notes }}</aside>
  </section>
  {% endfor %}
</div></div>
<script src="https://cdn.jsdelivr.net/npm/reveal.js@5/dist/reveal.js"></script>
<script>Reveal.initialize({hash: true, slideNumber: true});</script>
</body>
</html>
```

Create `` (Streamlit UI)

```python
import streamlit as st, os
from dotenv import load_dotenv
from pathlib import Path
from src.voice2slides.audio import transcribe_audio
from src.voice2slides.llm import plan_deck
from src.voice2slides.render import render_deck_html, export_pdf_from_html
from src.voice2slides.storage import Store

load_dotenv()
store = Store()

st.set_page_config(page_title="Voice2Slides", layout="wide")
st.title("🎙️ → 📑 Voice2Slides")

with st.sidebar:
    theme = st.selectbox("Theme", ["black","white","league","moon","night","serif","simple","solarized"], index=0)
    project = st.text_input("Project", value="default")

st.header("Upload or Record")
uf = st.file_uploader("Upload audio (WAV/MP3/M4A/WEBM)", type=["wav","mp3","m4a","webm"], accept_multiple_files=False)

if uf and st.button("Transcribe"):
    with st.spinner("Transcribing..."):
        transcript = transcribe_audio(uf.read())
    st.session_state["transcript"] = transcript
    st.success("Transcription ready.")
    st.text_area("Transcript", transcript, height=200)

if st.session_state.get("transcript") and st.button("Generate Deck"):
    with st.spinner("Generating deck..."):
        deck = plan_deck(st.session_state["transcript"]).model_dump()
    html_path = render_deck_html(deck, theme=theme)
    st.session_state["deck_html"] = str(html_path)
    st.session_state["deck_json"] = deck
    st.success("Deck generated.")

if st.session_state.get("deck_html"):
    st.header("Preview & Export")
    html_str = Path(st.session_state["deck_html"]).read_text(encoding="utf-8")
    st.components.v1.html(html_str, height=600, scrolling=True)
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Export PDF"):
            pdf_path = export_pdf_from_html(Path(st.session_state["deck_html"]))
            st.download_button("Download deck.pdf", data=open(pdf_path, "rb"), file_name="deck.pdf", mime="application/pdf")
    with c2:
        if st.button("Save to MongoDB"):
            deck_id = store.upsert_deck(st.session_state["deck_json"], st.session_state["transcript"], project)
            st.success(f"Saved deck: {deck_id}")
```

---

## 5) Local run & test

```bash
# 1) create .env from example and fill keys
cp .env.example .env

# 2) run Streamlit
uv run streamlit run app.py
```

Visit the URL shown in the terminal and test with a short audio file.

### Manual PDF fallback

Open the generated `artifacts/deck.html` in your browser with `?print-pdf` and print to PDF:

```
file:///.../artifacts/deck.html?print-pdf
```

---

## 6) Replit demo setup

Create ``

```yaml
run: "uv sync && python -m playwright install chromium && streamlit run app.py --server.port=3000 --server.headless=true"
```

**Replit Secrets**: Add `OPENAI_API_KEY`, `MONGODB_URI`, and (optionally) override model env vars.

**Notes**

- First run downloads Chromium (\~100MB). Subsequent runs are faster.
- For in‑browser recording, add `streamlit-webrtc` (TURN servers may be required on some networks). For the demo, upload is more reliable.

---

## 7) Optional: CLI utilities

Create `` (if you prefer API index creation):

```python
# Placeholder: most users create Vector Search index via Atlas UI using create_vector_index.json
```

---

## 8) Troubleshooting

- **Playwright fails**: ensure `uv run playwright install chromium` ran; if sandbox errors in containers: `p.chromium.launch(args=["--no-sandbox"])`.
- **PDF blank pages**: ensure `?print-pdf` query string is appended before calling `page.pdf()`.
- **Embeddings error**: Confirm index dims (1536) matches model; re‑create index if you change models.
- **Transcription weirdness**: Show transcript for user edits; then regenerate deck.
- **Large/odd audio**: Normalize with FFmpeg; enforce length < 3min.

---

## 9) Useful links

- OpenAI Models & Audio Transcription: [https://platform.openai.com/docs/models](https://platform.openai.com/docs/models) , [https://platform.openai.com/docs/api-reference/audio](https://platform.openai.com/docs/api-reference/audio)
- OpenAI Embeddings (text‑embedding‑3‑small): [https://platform.openai.com/docs/guides/embeddings](https://platform.openai.com/docs/guides/embeddings)
- OpenAI Pricing: [https://platform.openai.com/docs/pricing](https://platform.openai.com/docs/pricing)
- MongoDB Atlas Vector Search: [https://www.mongodb.com/docs/atlas/atlas-vector-search/](https://www.mongodb.com/docs/atlas/atlas-vector-search/)
- Reveal.js PDF Export: [https://revealjs.com/pdf-export/](https://revealjs.com/pdf-export/)
- Playwright Python: [https://playwright.dev/python/](https://playwright.dev/python/)
- Streamlit: [https://docs.streamlit.io/](https://docs.streamlit.io/)
- FFmpeg: [https://ffmpeg.org/](https://ffmpeg.org/)

