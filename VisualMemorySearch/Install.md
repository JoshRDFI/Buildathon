# Install.md — Setup & Environment

This sets up your **local indexer** and the **Streamlit search app**.  
Project root: `VisualMemorySearch/` with images in `VisualMemorySearch/screenshots/`.

---

## 0) Prereqs
- Python 3.12
- Ubuntu/WSL (NVIDIA RTX 4060 8GB available for local CLIP image embeddings)
- Git, curl

### NVIDIA / PyTorch (GPU optional but recommended)
No full CUDA toolkit required. We’ll install PyTorch wheels with CUDA runtime.

```bash
# Check GPU
nvidia-smi || echo "No NVIDIA GPU detected; will run on CPU."
```

---

## 1) Create project and screenshots folder
```bash
mkdir -p VisualMemorySearch/screenshots
cd VisualMemorySearch
```

---

## 2) uv environment & Python deps
```bash
# Install uv if not present
curl -LsSf https://astral.sh/uv/install.sh | sh
# New virtual env in .venv
uv venv
source .venv/bin/activate

# Upgrade pip (inside uv env)
uv pip install -U pip

# Core deps
uv add openai open_clip_torch pytesseract pillow opencv-python        pymongo dnspython pydantic pydantic-settings structlog tenacity        streamlit rapidfuzz imagehash

# Optional (better OCR locally)
uv add paddleocr

# PyTorch (CUDA wheels) — choose one that matches current PyTorch release
# Example for CUDA 12.4 wheels:
uv pip install --index-url https://download.pytorch.org/whl/cu124 torch torchvision torchaudio
# If no GPU or trouble with CUDA:
# uv pip install torch torchvision torchaudio
```

### System packages (OCR)
```bash
sudo apt-get update
sudo apt-get install -y tesseract-ocr tesseract-ocr-eng
```

---

## 3) Secrets & settings
Create `.env` in the project root (do **not** commit).

```dotenv
# .env (example)
OPENAI_API_KEY=sk-...
MONGODB_URI=mongodb+srv://<user>:<pass>@<cluster>/
MONGO_DB=visual_memory
MONGO_COL=screenshots
OPENCLIP_MODEL=ViT-L-14
```

Optionally add a `settings.py` (Pydantic) to load env vars and centralize knobs:

```python
# vms/settings.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    openai_api_key: str
    mongodb_uri: str
    mongo_db: str = "visual_memory"
    mongo_col: str = "screenshots"
    openclip_model: str = "ViT-L-14"
    text_embed_model: str = "text-embedding-3-small"
    caption_model: str = "gpt-4o-mini"

    class Config:
        env_prefix = ""
        env_file = ".env"

settings = Settings()
```

---

## 4) MongoDB Atlas setup

1. Create a free or M0+ cluster and get your `MONGODB_URI` (allow your IP).
2. Create database `visual_memory` and collection `screenshots`.
3. Create **Atlas Search** index for BM25 (name: `vms_text_idx`):
   ```json
   {
     "mappings": { "dynamic": false, "fields": {
       "ocr_text": { "type": "string" },
       "caption":  { "type": "string" },
       "tags":     { "type": "string" }
     }}
   }
   ```
4. Create **Vector Search** index for vectors (name: `vms_vector_idx`):
   ```json
   {
     "fields": [
       { "type":"knnVector", "path":"vec_text",  "numDimensions":1536, "similarity":"cosine" },
       { "type":"knnVector", "path":"vec_image", "numDimensions":1024, "similarity":"cosine" }
     ]
   }
   ```
   > Ensure the `numDimensions` match your actual embedding sizes. If you switch CLIP backbones, update this accordingly.

---

## 5) Put screenshots in place
Add `.png` and `.jpg` files under:
```
VisualMemorySearch/screenshots/
```

---

## 6) Index your screenshots (local)
Create `indexer/index_folder.py` (or reuse the example in `INITIAL.md`) and run:

```bash
uv run indexer/index_folder.py --root VisualMemorySearch/screenshots --batch 64
```

Expected output: upserts into MongoDB with vectors, text, tags, colors, spans.

---

## 7) Run the Streamlit app (local)
Create `app/streamlit_app.py` (use the sketch in `INITIAL.md` as a starting point). Then:

```bash
uv run streamlit run app/streamlit_app.py
```

Open the URL shown in the console. Try queries like:
- `error message about auth`
- `screenshot with blue button`

---

## 8) Replit demo tips
- Add your files to a Replit project; set **Secrets** for `OPENAI_API_KEY` and `MONGODB_URI`.
- Replit **Run command**:
  ```bash
  uv run streamlit run app/streamlit_app.py --server.port=8000 --server.address=0.0.0.0
  ```
- Seed Atlas with a small dataset beforehand so the demo is instant.

---

## 9) Useful scripts (optional `pyproject.toml` tasks)
```toml
[project]
name = "visual-memory-search"
version = "1.0.0"
requires-python = ">=3.12"
dependencies = [
  "openai",
  "open_clip_torch",
  "pytesseract",
  "pillow",
  "opencv-python",
  "pymongo",
  "dnspython",
  "pydantic",
  "pydantic-settings",
  "structlog",
  "tenacity",
  "streamlit",
  "rapidfuzz",
  "imagehash",
]

[tool.uv.workspace]
members = []

[tool.uv]
# you can pin versions or add scripts here later
```

---

## 10) Smoke test
```bash
# 1) Put 3–5 images into VisualMemorySearch/screenshots
# 2) Index
uv run indexer/index_folder.py --root VisualMemorySearch/screenshots
# 3) Query (temporary CLI or Streamlit)
uv run python -c "from search_backend import fuse; print(fuse('blue button'))"
```

### Troubleshooting
- **Vector dimension error**: Recreate vector index with correct `numDimensions`.
- **Tesseract missing**: Install `tesseract-ocr` and try `--psm 6`.
- **No GPU**: CLIP runs on CPU; slower but fine for queries. For indexing, batch and downscale images.
- **Atlas auth/IP**: Add your IP to Atlas Network Access; verify DB/collection names.
- **Costs**: Cache OpenAI calls (captions + text embeddings) by image hash to cut spend.
